#!/usr/bin/env python3
"""The guard of the mentor tools: what keeps a person's words safe and a plan honest. It has no command of its own. The
run keeper, the check-in log and the text checker use it, and it is saved beside them.

  Dates        resolve() reads the day a person's words name, the ordinary ways people write one in English and in
               Spanish. When the words can mean two days, or none, it says what to ask. It never guesses.
  Protected    A protected decision is the decision itself on: ending or changing a marriage, a family relationship or
               custody; starting, stopping or changing a medical treatment or a medicine; a legal action; a tax
               position; taking a loan or making an investment; firing or disciplining a named person. It is recorded
               under "mine" in the person's words with who to talk to, and it is never planned. The gate is the guide's
               own recorded answer for each line of the plan. The patterns here are a backstop with known gaps.
  Shapes       An answer in the wrong shape, and words the page could not print, are refused when they are saved.
  Writing      A file is written whole or not at all, never through a link, one writer at a time, and only in a folder
               that is the tool's own.

Standard library only. No network.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import contextlib, datetime, errno, json, os, re, tempfile, time  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mentor_text as mt  # noqa: E402
from mentor_text import *  # noqa: E402,F401,F403

I = re.I

# ---- dates
SOON = ((re.compile(r"\bday\s+after\s+tomorrow\b|\bpasado\s+ma[n\u00f1]ana\b", I), 2), (re.compile(r"\b(?:today|tonight|hoy|esta\s+noche)\b", I), 0),
        (re.compile(r"\btomorrow\b|(?<!la )(?<!pasado )\bma[n\u00f1]ana\b", I), 1))
# Dates typed with a dot or a hyphen carry their year (6.30.27, 06-30-2027): "6.30" alone is a time or an amount.
SEP_DATE = re.compile(r"(?<![\d/.$:-])(\d{1,2})([.-])(\d{1,2})\2(\d{4}|\d{2})(?![\d/:.-])")
ORDINALS = ("first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth "
            "twenty-first twenty-second twenty-third twenty-fourth twenty-fifth twenty-sixth twenty-seventh twenty-eighth twenty-ninth thirtieth thirty-first").split()
NUMS_ES = ("uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince diecis\u00e9is diecisiete dieciocho diecinueve veinte veintiuno veintid\u00f3s veintitr\u00e9s "
           "veinticuatro veinticinco veintis\u00e9is veintisiete veintiocho veintinueve treinta").split() + ["treinta y uno"]
COUNT_WORDS = dict({w: n for n, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}, a=1, an=1, un=1, una=1,
                   **{w: n for n, w in enumerate(NUMS_ES[:12], 1)})
ORD_OF = re.compile(r"\b(?:the\s+)?(" + "|".join(sorted(ORDINALS, key=len, reverse=True)).replace("-", "[- ]") + r"|\d{1,2}(?:st|nd|rd|th)?)\s+(?:day\s+)?of\s+" , I)
NUM_DE = re.compile(r"\b(primero|" + "|".join(sorted(NUMS_ES, key=len, reverse=True)).replace(" ", r"\s+") + r")\s+de\s+(?=[a-z])", I)
YEAR_END = re.compile(r"\bend\s+of\s+(?:the|this|(next))\s+year\b|\byear[- ]?end\b|\bfin(?:al(?:es)?)?\s+del?\s+a[n\u00f1]o\b|\bantes\s+de\s+que\s+(?:termine|acabe)\s+el\s+a[n\u00f1]o\b", I)
MONTH_END = re.compile(r"\bend\s+of\s+(?:the|this)\s+month\b|\bmonth[- ]end\b|\bfin(?:al(?:es)?)?\s+de\s+(?:este\s+)?mes\b", I)
IN_SPAN = re.compile(r"\b(?:in|within|en|dentro\s+de)\s+(\d{1,3}|" + "|".join(sorted(COUNT_WORDS, key=len, reverse=True)) + r")\s+(days?|weeks?|months?|d[i\u00ed]as?|semanas?|mes(?:es)?)\b", I)
DAY_ES = r"(?:lunes|martes|mi[e\u00e9]rcoles|jueves|viernes|s[a\u00e1]bado|domingo)"
NEXT_DAY = re.compile(r"\bnext\s+(?:mon|tues|wednes|thurs|fri|satur|sun)day\b|\bpr[o\u00f3]ximo\s+" + DAY_ES + r"\b|\b" + DAY_ES + r"\s+(?:pr[o\u00f3]ximo|que\s+viene)\b", I)
PAST_DAY = re.compile(r"\blast\s+(?:mon|tues|wednes|thurs|fri|satur|sun)day\b(?!\s+(?:of|in)\b)|\b" + DAY_ES + r"\s+pasado\b|\byesterday\b|\bayer\b", I)
FROM_NOW = re.compile(r"\b(an?|one|two|three|four|\d{1,2})\s+(weeks?|days?)\s+from\s+(today|tomorrow|now)\b|\bde\s+hoy\s+en\s+(ocho|quince)\b|\b(?:en|dentro\s+de)\s+(ocho|quince)\s+d[i\u00ed]as\b", I)
DAY_NUM_ES = re.compile(r"\b" + DAY_ES + r"\s+(\d{1,2})\b(?!\s*(?:de\s+(?!las?\s+\d)[a-z]|[/:.-]\d|h\b|[ap]\.?\s?m\b))", I)
MONTHS_FULL = ("january february march april may june july august september october november december".split(), "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())
BEFORE_MONTH = re.compile(r"\b(before|antes\s+de)\s+(" + "|".join(MONTHS_FULL[0] + MONTHS_FULL[1]) + r")\b(?!\s+\d{1,2}\b(?!\d))(,?\s+(?:de\s+)?)?(\d{4})?", I)
QUARTER = re.compile(r"\b(?:the\s+)?(?:end\s+of\s+)?(?:the\s+)?Q([1-4])\b", I)
GOAL_FORMS = "A goal needs a date of its own: June 30, 6/30/27, the 30th of June, the end of June, the end of the year and in 90 days all work. A day of the week alone is not a goal's date."


def before_month(m):
    """"before July" is the last day of June: the month before, and the year before for January with a year."""
    names = MONTHS_FULL[m.group(2).lower() in MONTHS_FULL[1]]
    i, year = names.index(m.group(2).lower()), m.group(4)
    return "{} {}{}{}".format(m.group(1), names[i - 1], m.group(3) or "", (int(year) - (i == 0)) if year else "")
WEEKEND = re.compile(r"\b(?:this|the|next)\s+weekend\b|\b(?:este|el)\s+fin\s+de\s+semana\b", I)
THE_NTH = re.compile(r"\bthe\s+(\d{1,2})(?:st|nd|rd|th)\b(?=\s*(?:$|[,.;!?)]|at\b|in\s+the\b|by\b|around\b|before\b|after\b))|\b(?:el\s+(?:d[i\u00ed]a\s+)?|del\s+d[i\u00ed]a\s+)(\d{1,2})\b(?=\s*(?:$|[,.;!?)]|a\s+las?\b|por\s+la\b|en\s+la\b))", I)
MID_MONTH = re.compile(r"\b(?:mid(?:dle\s+of)?[- ]?\s*|mediados\s+de\s+)" + MONTH_NAME + r"\b(?:,?\s+(?:de\s+)?(\d{4})\b)?", I)
SPANISH = re.compile(r"\b(?:el|para|del|antes|voy|d[i\u00ed]a)\b", I)
# Read it right or ask, never guess. Words about a day that the reader did not use mean the phrase says more than was read,
# so the person is asked for the day itself: "Monday week", "the first Monday of February", "el martes en ocho".
WD = r"(?:(?:mon|tues|wednes|thurs|fri|satur|sun)days?|" + DAY_ES + r")"
UNREAD = re.compile(
    r"\b(?:mid|bi)?-?week(?:s|ly|ends?)?\b|\bfortnight\w*|\bmonth(?:s|ly)?\b|\bnext\b|\bfollowing\b|\bafter\s+(?:next|that|this)\b|\b(?:every|each|other|alternate)\b|"
    r"\b(?:first|second|third|fourth|fifth|last|1st|2nd|3rd|4th|5th)\s+(?:business\s+|working\s+)?(?:day\b|" + WD + r"\b)|\bday\s+(?:after|before|following)\b|"
    r"\b(?:after|from|past|since|following)\s+(?:the\s+|this\s+|that\s+)?(?:" + WD + r"\b|tomorrow\b|today\b|the\s+\d)|\b" + WD + r"\s+(?:after|from\s+now)\s*$|\b" + WD + r"\s+from\s+now\b|"
    r"\b(?:easter|christmas|thanksgiving|new\s+year\w*|labor\s+day|memorial\s+day|the\s+holidays?|payday|navidad|pascua|semana\s+santa|a[n\u00f1]o\s+nuevo|reyes|feriado|puente)\b|"
    r"\bsemanas?\b|\bquincenas?\b|\bmes(?:es)?\b|\bocho\b|\bquince\b|\b(?:sub)?siguientes?\b|\bpr[o\u00f3]xim[oa]s?\b|\bque\s+(?:viene|entra|sigue)\b|\bcada\b|\botr[oa]s?\b|"
    r"\b(?:primer[oa]?|segund[oa]|tercer[oa]?|cuart[oa]|[u\u00fa]ltim[oa])\s+(?:d[i\u00ed]a\b|" + DAY_ES + r"\b)|\bd[i\u00ed]a\s+(?:despu[e\u00e9]s|antes|siguiente)\b|"
    r"\b(?:despu[e\u00e9]s\s+del?|desde\s+el|pasado\s+el)\s+(?:" + DAY_ES + r"\b|ma[n\u00f1]ana\b|hoy\b|\d)|\b(?:days?|d[i\u00ed]as?|weeks?|semanas?)\s+(?:after|before|from|despu[e\u00e9]s|antes)\b", I)
# A step's day is one day. A clock time is not part of it ("Monday 8/9 am" is Monday, at eight or nine), and words that offer
# two days, a span of days, or the day it is not, are asked about: "the 4th or the 5th", "Jan 4-6", "any day but Friday".
AMPM = r"(?:\s*[ap]\.?\s?m\b\.?)"
HOUR = r"\d{1,2}(?:[:.]\d{2})?"
CLOCKS = re.compile(r"\b(?:at|around|about|a\s+las?|como\s+a\s+las?|tipo)\s+" + HOUR + AMPM + r"?(?:\s*(?:/|-|or|o|to|a)\s*(?:las?\s+)?" + HOUR + AMPM + r"?)?(?!\s*(?:/|-)\s*\d)(?!(?:st|nd|rd|th)\b)|"
                    r"\b(?:from|de)\s+(?:las?\s+)?" + HOUR + AMPM + r"?\s*(?:to|until|till|a|-)\s*(?:las?\s+)?" + HOUR + AMPM + r"?(?!\s+de\s+[a-z])|"
                    r"\b" + HOUR + r"(?:\s*(?:/|-|or|o|to|a)\s*" + HOUR + r")?" + AMPM + r"|\b\d{1,2}:\d{2}\b(?:\s*(?:-|or|o|to|a)\s*\d{1,2}:\d{2}\b)?|\b(?:noon|midday|midnight|mediod[i\u00ed]a|medianoche)\b|\bmenos\s+(?:cuarto|diez|cinco|veinte)\b", I)
DAYISH = (r"(?:\d{1,2}(?:st|nd|rd|th)?\b|" + WD + r"\b|tomorrow\b|today\b|tonight\b|ma[n\u00f1]ana\b|hoy\b|pasado\b|" + MONTH_NAME + r"\b|(?:first|second|third|fourth|fifth|primero)\b)")
TWO_DAYS = re.compile(r"\b(?:or|o|u)\s+(?:(?:on|by|maybe|perhaps|else|quiz[a\u00e1]s?|tal\s+vez|si\s+no|para)\s+)*(?:the\s+|el\s+|la\s+)?(?:d[i\u00ed]a\s+)?" + DAYISH, I)
DAY_SPAN = re.compile(r"\b(?:between|entre)\b[^.;]*?\b(?:and|y)\b\s*(?:the\s+|el\s+)?" + DAYISH + r"|\b\d{1,2}(?:st|nd|rd|th)?\s*(?:-|\u2013|to|through|thru|until|till|al?|hasta)\s*(?:the\s+|el\s+)?\d{1,2}(?:st|nd|rd|th)?\b(?!\s*[/.:-]\s*\d)|"
                      r"\b" + WD + r"\s*(?:-|\u2013|to|through|thru|until|till|a|al|hasta)\s*(?:el\s+)?" + WD + r"\b|\b(?:from|desde|del?)\s+(?:the\s+|el\s+)?" + DAYISH + r"[^.;]*?\b(?:to|through|until|till|al?|hasta)\s+(?:the\s+|el\s+)?" + DAYISH, I)
NOT_THE_DAY = re.compile(r"\b(?:any|some|one|whichever)\s+(?:day|time)\b|\banyday\b|\banytime\b|\bwhenever\b|\bcualquier\s+(?:d[i\u00ed]a|momento)\b|\balg[u\u00fa]n\s+d[i\u00ed]a\b|\bcuando\s+(?:sea|pueda|se\s+pueda)\b|"
                         r"\b(?:but|except|excepto|salvo|menos|other\s+than)\s+(?:not\s+)?(?:on\s+)?(?:the\s+|el\s+|los\s+)?" + DAYISH + r"|\b(?:not|never|no|nunca)\s+(?:on\s+|en\s+)?(?:a\s+|the\s+|el\s+|los\s+|un\s+)?" + WD + r"\b|"
                         r"\b(?:not|no|instead\s+of|rather\s+than|en\s+(?:vez|lugar)\s+de(?:l|\s+el)?)\s+(?:on\s+)?(?:the\s+|el\s+)?(?:d[i\u00ed]a\s+)?\d{1,2}(?:st|nd|rd|th)?\b(?!\s*(?:[:.]\d|[ap]\.?\s?m\b|minutes?|hours?|minutos?|horas?|d[i\u00ed]as?|days?|weeks?|semanas?|later))", I)
# "Friday 8", "Tuesday 6th": a weekday and a bare number is that day of the month when the weekday fits it, and is asked about when it does not. A number with a clock mark or a span of hours is the hour.
DAY_NUM_EN = re.compile(r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\s+(\d{1,2})(?:st|nd|rd|th)?\b(?!\s*(?:[/:.-]\s*\d|(?:to|or|and)\s+\d|[ap]\.?\s?m\b|o.?clock|sharp|ish|hours?|minutes?|weeks?|days?|months?|" + MONTH_NAME + r"\b))", I)
# Two days of the month in one answer, however they are joined ("the 5th and the 7th", "the 11th, maybe the 12th", "Jan 5 + 7", "el 5, 7"): asked about, never picked.
DAY_NO = re.compile(r"\b(?:the|el|d[i\u00ed]a|del|al)\s+(\d{1,2})(?:st|nd|rd|th)?\b(?!\s*(?:[:.]\d|[ap]\.?\s?m\b))|\b(\d{1,2})(?:st|nd|rd|th)\b|\b" + MONTH_NAME + r"\.?\s+(\d{1,2})\b(?!\d)|\b(\d{1,2})\s+(?:de\s+)?" + MONTH_NAME + r"\b|"
                    r"(?<=\d)(?:st|nd|rd|th)?\s*(?:,|\+|&|/|\band\b|\by\b|\bthen\b|\bluego\b|\bmaybe\b|\belse\b)\s*(\d{1,2})\b(?!\s*(?:[:.]\d|[ap]\.?\s?m\b|\d))", I)
# Two months in one answer ("the end of May or June", "marzo o abril"), for a goal's date as for a step's day.
TWO_MONTHS = re.compile(r"\b" + MONTH_NAME + r"\b\.?,?\s+(?:(?:or|o|u|and|y|maybe|perhaps|possibly|else|then|luego|quiz[a\u00e1]s?|tal\s+vez|si\s+no|if\s+not)\s+)+(?:(?:by|in|para|en|a)\s+)?(?:the\s+)?(?:end\s+of\s+|fin(?:al(?:es)?|es)?\s+de\s+|mid[- ]?\s*|mediados\s+de\s+)?" + MONTH_NAME + r"\b(?!\s+\d{1,2}\b)", I)
THIS_WEEK = re.compile(r"\bthis\s+week\b|\besta\s+semana\b", I)
DATE_FORMS = "June 30, 6/30/27, the 30th of June, the end of June, the end of the year, in 90 days, Thursday and tomorrow all work."


# What to ask, in Spanish, for a run in Spanish: the same sentences, so the guide can say them as they are.
ASK_ES = {
    "It names a date that is not on the calendar. Ask which day they mean.": "Nombra una fecha que no est\u00e1 en el calendario. Pregunta qu\u00e9 d\u00eda quiere decir.",
    "It names more than one date: {}. Ask which one is meant, and do not pick one.": "Nombra m\u00e1s de una fecha: {}. Pregunta cu\u00e1l es, y no elijas una.",
    "It names a day that has already passed. Ask for a day from today on.": "Nombra un d\u00eda que ya pas\u00f3. Pide un d\u00eda de hoy en adelante.",
    "A weekend is two days: {} and {}. Ask which day, and do not pick one.": "Un fin de semana son dos d\u00edas: {} y {}. Pregunta qu\u00e9 d\u00eda, y no elijas uno.",
    '"Next {}" can mean two days: {} or {}. Ask which, and do not pick one.': '"El pr\u00f3ximo {}" puede ser dos d\u00edas: {} o {}. Pregunta cu\u00e1l, y no elijas uno.',
    "It names more than one day of the week: {}. Ask which one, and do not pick one.": "Nombra m\u00e1s de un d\u00eda de la semana: {}. Pregunta cu\u00e1l, y no elijas uno.",
    "It names no day that can be found on a calendar. ": "No nombra un d\u00eda que se pueda encontrar en un calendario. ",
    'It holds words about the day that were not read ("{}"), so the day is not guessed. Ask for the day itself, with its date, such as {}.':
        'Tiene palabras sobre el d\u00eda que no se leyeron ("{}"), as\u00ed que el d\u00eda no se adivina. Pide el d\u00eda mismo, con su fecha, por ejemplo {}.',
    "{} is a {}, not a {}. Ask which is right, the date or the weekday.": "El {} es {}, no {}. Pregunta cu\u00e1l es correcto, la fecha o el d\u00eda de la semana.",
    "{} is before the day this was made, {}. Ask for a day from then on.": "El {} es anterior al d\u00eda en que se hizo esto, el {}. Pide un d\u00eda de ah\u00ed en adelante.",
    'It offers two days ("{}"). Ask which one, and do not pick one.': 'Ofrece dos d\u00edas ("{}"). Pregunta cu\u00e1l, y no elijas uno.',
    'It names a span of days ("{}"), and a step has one day. Ask which day, and do not pick one.': 'Nombra varios d\u00edas seguidos ("{}"), y un paso tiene un solo d\u00eda. Pregunta qu\u00e9 d\u00eda, y no elijas uno.',
    'It says which day it is not, or leaves the day open ("{}"). Ask for the one day itself, and do not pick one.': 'Dice qu\u00e9 d\u00eda no es, o deja el d\u00eda abierto ("{}"). Pide el d\u00eda mismo, y no elijas uno.',
    DATE_FORMS: "Sirven, por ejemplo: 30 de junio, 30/6/27, el 30 de junio, fin de junio, fin de a\u00f1o, en 90 d\u00edas, el jueves y ma\u00f1ana.",
    GOAL_FORMS: "Una meta necesita su propia fecha: sirven 30 de junio, 30/6/27, fin de junio, fin de a\u00f1o y en 90 d\u00edas. Un d\u00eda de la semana solo no es la fecha de una meta.",
    'It offers two days of the month ("{}"). Ask which one, and do not pick one.': 'Ofrece dos d\u00edas del mes ("{}"). Pregunta cu\u00e1l, y no elijas uno.',
    'It names two months ("{}"). Ask which one is meant, and do not pick one.': 'Nombra dos meses ("{}"). Pregunta cu\u00e1l es, y no elijas uno.',
    "The first step needs a day that can be found on a calendar, from today on. {} Ask once: which day?": "El primer paso necesita un d\u00eda que se pueda encontrar en un calendario, de hoy en adelante. {} Pregunta una vez: \u00bfqu\u00e9 d\u00eda?",
    "This goal needs a by-when. {} Ask once: by which day?": "Esta meta necesita una fecha l\u00edmite. {} Pregunta una vez: \u00bfpara qu\u00e9 d\u00eda?",
    "This row needs a day that can be found on a calendar. {} Ask which day.": "Esta fila necesita un d\u00eda que se pueda encontrar en un calendario. {} Pregunta qu\u00e9 d\u00eda.",
    '"{}" is {}. Say that date back to the person with its weekday, and show it that way on the page.': '"{}" es {}. Dile esa fecha a la persona con su d\u00eda de la semana, y mu\u00e9strala as\u00ed en la p\u00e1gina.',
    "{} has passed. Ask for a day from today on.": "El {} ya pas\u00f3. Pide un d\u00eda de hoy en adelante.",
    "Dates read: {} more answers in this save name a day, and each was read and is shown on the page with its date. Say back the first one, and any other the person asks about.":
        "Fechas le\u00eddas: {} respuestas m\u00e1s de este guardado nombran un d\u00eda; cada una se ley\u00f3 y sale en la p\u00e1gina con su fecha. Repite la primera, y cualquier otra que la persona pregunte.",
    ' Then save the day they say beside the goal, and it is the date whatever else the sentence names: {{"by_when": {{"{}": "June 30, 2027"}}}}':
        ' Luego guarda el d\u00eda que diga junto a la meta, y esa es la fecha, nombre lo que nombre la frase: {{"by_when": {{"{}": "30 de junio de 2027"}}}}',
    " and ": " y "}


def in_lang(run, sentence):
    """A sentence about a date, in Spanish for a run in Spanish, so the whole message to the guide is in one language."""
    return ASK_ES.get(sentence, sentence) if isinstance(run, dict) and run.get("lang") == "es" else sentence


def add_months(d, n):
    """The same day n months on, or the last day of that month when it is shorter."""
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    last = (datetime.date(y + m // 12, m % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return datetime.date(y, m, min(d.day, last))


def resolve(text, since="", base=None, weekdays=True, year=None, es=False):
    """read_day, with what to ask said in Spanish for a run in Spanish."""
    say = (lambda s: ASK_ES.get(s, s)) if es else (lambda s: s)
    when, ask = read_day(text, since, base, weekdays, year, es, say)
    return when, ask


# A goal's date is its deadline: what follows "by", "before", "para el", "antes de" and the like. Months and phrases elsewhere
# in the sentence ("month end closing", "every Saturday in December", "prom season in May", "cada fin de mes") are the goal's
# own wording and are never a second date.
DEADLINE = re.compile(r"\b(?:by|before|until|till|no\s+later\s+than|on\s+or\s+before|due(?:\s+on)?|para\s+antes\s+del?|para(?:\s+el|\s+la)?|antes\s+del?|a\s+m[a\u00e1]s\s+tardar(?:\s+el)?|hasta(?:\s+el)?|"
                      r"(?:in|within|en|dentro\s+de)(?=\s+(?:\d{1,3}|" + "|".join(sorted(COUNT_WORDS, key=len, reverse=True)) + r")\s+(?:days?|weeks?|months?|d[i\u00ed]as?|semanas?|mes(?:es)?)\b))\b", I)
DATE_START = re.compile(r"\s*(?:(?:the|el|la|this|este)\s+)?(?:(?:very\s+)?(?:end|last\s+day|middle|mid|fin|finales?|mediados)\b|(?:year|month)[- ]?end\b|d[i\u00ed]a\s+\d|\d|" + MONTH_NAME + r"\b|Q[1-4]\b|(?:" + "|".join(ORDINALS[:31]) + r"|primero)\s+(?:of|de)\b|(?:"
                        + "|".join(sorted(NUMS_ES, key=len, reverse=True)).replace(" ", r"\s+") + r")\s+de\b)", I)
EITHER = re.compile(r"^(?:or|o|u|maybe|perhaps|quiz[a\u00e1]s?)$", I)


def deadline(text, since, base, year, es, say):
    """(the day, "") for the deadline a goal's sentence names after "by", "before", "para el" and the like; (None, what to
    ask) when the deadline itself offers two days or two months; (None, "") when the sentence has no such phrase."""
    for m in reversed(list(DEADLINE.finditer(text))):
        span = m.group(0).split()[0].lower() in ("in", "within", "en", "dentro")
        if not span and not DATE_START.match(text, m.end()):
            continue
        words = text[m.start():].split()[:9]
        either = next((k for k, w in enumerate(words) if k and EITHER.match(w.strip(",.;"))), 0)  # "by June 30 or July 15": the deadline itself is open
        ask = ""
        for n in range(len(words), len(words) - 1 if either else 1, -1):  # an open deadline is read whole or asked about, never cut down to its first half
            when, why = read_day(" ".join(words[:n]), since, base, False, year, es, say, whole=True)
            if when:
                return when, ""
            ask = ask or why
        if either:
            return None, ask
    return None, ""


def read_day(text, since="", base=None, weekdays=True, year=None, es=False, say=lambda s: s, whole=False):
    """(the day, "") for the day a person's words name, or (None, what to ask, in plain words). It reads a written date,
    a month and a day, "the 30th of June", "the first of March", 6/30/27, 6/30, 6.30.27 and 06-30-2027, "the end of June",
    "mid July", "by June 2027", "the end of the year", "in 90 days", "within six months", "today", "tomorrow", "the day after
    tomorrow", "the 5th", and a weekday by itself (the next one). Numbers with a slash are read the American way, month
    first, unless the first number cannot be a month, or the run is in Spanish (es) or the words are: then the day comes
    first. A date with no year is the next such date from `since` on, the day of the run. "Today", "tomorrow", "in 90 days"
    and a weekday by itself count from `base`, the day the answer is saved. `year` is the year of the plan, for "the end of
    the year". Words that can mean two days ("next Friday", "this weekend") are never guessed: the message names both days
    to ask about. A date that is not real, one before the run, and a weekday that is not the weekday of its date are not
    days, and the message says which. weekdays=False is for a goal, where "Fridays" is part of the goal and not its day, and
    where the deadline is what follows "by", "before", "para el" or "antes de" (see deadline): a month or "month end"
    elsewhere in the sentence is the goal's wording. With no such phrase the whole sentence is read, and a written date
    (June 30, 6/30/27) wins over a loose one (a month by itself, "month end", "in 90 days")."""
    text = re.sub(r"[\s.;,]+$", "", str(text if text is not None else ""))  # a full stop after the date is not part of it
    run_es, names = es, (DAY_NAMES_ES if es else DAY_NAMES)
    if not weekdays and not whole:  # a goal: the deadline is read by itself, and the rest of the sentence is the goal's wording
        when, ask = deadline(text, since, base, year, es, say)
        if when or ask:
            return when, ask
    m = TWO_MONTHS.search(text)  # in a goal's sentence "and" may join two months that are part of the goal, so there only "or" and "maybe" are asked about
    if m and m.group(1)[:3].lower() != m.group(2)[:3].lower() and (weekdays or not re.search(r"\b(?:and|y|then|luego)\b", m.group(0), I)):
        return None, say('It names two months ("{}"). Ask which one is meant, and do not pick one.').format(m.group(0).strip())
    if weekdays:  # a step's day: the clock time is set aside, and two days, a span of days or "any day but" are asked about
        dated = SEP_DATE.sub(" ", ISO_DATE.sub(" ", US_DATE.sub(lambda m: m.group(0) if not re.match(AMPM, text[m.end():], I) else " ", text)))
        plain = CLOCKS.sub(" ", dated)
        if re.search(r"\b" + WD + r"\b", plain, I) and not re.search(r"\b" + MONTH_NAME + r"\b", plain, I):  # "Monday 9 to 11" written with a hyphen, and "9 to 5 on Monday": a weekday and two bare numbers are that day's hours
            plain = re.sub(r"(?<!\bthe\s)(?<!\bel\s)(?<!\bdel\s)(?<!\bal\s)\b\d{1,2}\s*(?:-|\u2013|to|a)\s*\d{1,2}\b(?!(?:st|nd|rd|th)\b)", " ", plain, flags=I)
        for rx, ask in ((NOT_THE_DAY, 'It says which day it is not, or leaves the day open ("{}"). Ask for the one day itself, and do not pick one.'),
                        (DAY_SPAN, 'It names a span of days ("{}"), and a step has one day. Ask which day, and do not pick one.'), (TWO_DAYS, 'It offers two days ("{}"). Ask which one, and do not pick one.')):
            m = rx.search(plain)
            if m:
                return None, say(ask).format(m.group(0).strip())
        nos = [next(g for g in m.groups() if g and g.isdigit()) for m in DAY_NO.finditer(re.sub(r"\b\d{1,4}\s*[/.]\s*\d{1,2}(?:\s*[/.]\s*\d{1,4})?\b", " ", plain))]  # 6/30/27 is one date, written in numbers
        if len({int(n) for n in nos}) > 1:
            return None, say('It offers two days of the month ("{}"). Ask which one, and do not pick one.').format(say(" and ").join(dict.fromkeys(str(int(n)) for n in nos)))
        text = re.sub(r"\s+", " ", CLOCKS.sub(lambda m: " " if re.search(r"[/-]|\bor\b|\bo\b", m.group(0), I) else m.group(0), text)).strip()  # "8/9 am" is a time, never August 9
    text = BEFORE_MONTH.sub(before_month, QUARTER.sub(lambda m: "the end of " + MONTHS_FULL[0][int(m.group(1)) * 3 - 1], re.sub(r"\blast\s+day\s+of\b", "end of", text, flags=I)))
    try:
        start = datetime.date.fromisoformat(str(since)[:10])
    except ValueError:
        start = None
    base = max(x for x in (base, start, datetime.date.min) if x)
    first = start or base
    es = bool(es or SPANISH.search(text))
    ahead = lambda m, d: next(datetime.date(y, m, d) for y in (first.year, first.year + 1) if datetime.date(y, m, d) >= first)  # noqa: E731
    two = lambda y: int(y) + (2000 if len(y) == 2 else 0)  # noqa: E731

    def numeric(a, b, y):  # two numbers and perhaps a year: which is the month
        a, b = int(a), int(b)
        m, d = (b, a) if (a > 12 >= b) or (es and not b > 12 >= a) else (a, b)
        return datetime.date(two(y), m, d) if y else ahead(m, d)
    norm = ORD_OF.sub(lambda m: "{} of ".format(ORDINALS.index(re.sub(r"\s+", "-", m.group(1).lower())) + 1 if not m.group(1)[0].isdigit() else re.match(r"\d+", m.group(1)).group(0)), text)
    norm = re.sub(r"\b(\d{1,2}) of " + MONTH_NAME + r"\b", lambda m: "{} {}".format(m.group(2), m.group(1)), norm, flags=I)
    norm = NUM_DE.sub(lambda m: "{} de ".format(1 if m.group(1).lower() == "primero" else NUMS_ES.index(re.sub(r"\s+", " ", m.group(1).lower())) + 1), norm)
    found = []
    try:
        found += [d if d else None for d in days_in(norm, first.isoformat() if first > datetime.date.min else "")[0]]
        rest = MONTH_DAY.sub(" ", ISO_DATE.sub(" ", norm))
        for a, _, b, y in SEP_DATE.findall(rest):
            found.append(numeric(a, b, y))
        rest = SEP_DATE.sub(" ", rest)
        for a, b, y in US_DATE.findall(rest):
            found.append(numeric(a, b, y))
        rest = US_DATE.sub(" ", rest)
        exact = [x for x in found if x]
        for m1, y1 in MID_MONTH.findall(rest):
            found.append(datetime.date(int(y1), MONTH_NO[m1[:3].lower()], 15) if y1 else ahead(MONTH_NO[m1[:3].lower()], 15))
        for m1, y1, m2, y2 in MONTH_ONLY.findall(MID_MONTH.sub(" ", rest)):
            month, yr = MONTH_NO[(m1 or m2)[:3].lower()], y1 or y2
            last = lambda y: datetime.date(y + month // 12, month % 12 + 1, 1) - datetime.timedelta(days=1)  # noqa: E731
            found.append(last(int(yr)) if yr else next(last(y) for y in (first.year, first.year + 1) if last(y) >= first))
        if base > datetime.date.min:
            for m in YEAR_END.finditer(rest):
                y = (int(year) if year else first.year) + (1 if m.group(1) else 0)
                found.append(datetime.date(y if datetime.date(y, 12, 31) >= first else y + 1, 12, 31))
            if MONTH_END.search(rest):
                found.append(add_months(base.replace(day=1), 1) - datetime.timedelta(days=1))
            for n, unit, frm, es1, es2 in FROM_NOW.findall(rest):
                days = 7 if (es1 or es2).lower() == "ocho" else 14 if es1 or es2 else (1 if n.lower() in ("a", "an") else int(n) if n.isdigit() else COUNT_WORDS[n.lower()]) * (7 if unit.lower().startswith("w") else 1)
                found.append(base + datetime.timedelta(days=days + (frm.lower() == "tomorrow")))
            for n, unit in IN_SPAN.findall(FROM_NOW.sub(" ", rest)):
                n, unit = int(n) if n.isdigit() else COUNT_WORDS[n.lower()], unit.lower()
                found.append(add_months(base, n) if unit.startswith("m") else base + datetime.timedelta(days=n * (7 if unit[0] in "ws" else 1)))
    except (ValueError, StopIteration, OverflowError):
        return None, say("It names a date that is not on the calendar. Ask which day they mean.")
    found = [d for d in found if d]
    if not weekdays and not whole and len(set(found)) > 1 and len(set(exact)) == 1:  # in a goal, one written date beside "month end" or a month by itself is the date
        found = exact[:1]
    days = sorted(n for n, rx in enumerate(WEEKDAY) if rx.search(text))
    named = days if weekdays else []
    known = base > datetime.date.min
    if len(set(found)) > 1:
        return None, say("It names more than one date: {}. Ask which one is meant, and do not pick one.").format(say(" and ").join(plain_date(d, run_es) for d in sorted(set(found))[:3]))
    if not found and PAST_DAY.search(text):
        return None, say("It names a day that has already passed. Ask for a day from today on.")
    if not found and known and WEEKEND.search(text):
        sat = base + datetime.timedelta(days=(5 - base.weekday()) % 7 + (7 if re.search(r"\bnext\b", text, I) else 0))
        return None, say("A weekend is two days: {} and {}. Ask which day, and do not pick one.").format(plain_date(sat, run_es, False, True), plain_date(sat + datetime.timedelta(days=1), run_es, False, True))
    if not found and known and NEXT_DAY.search(text) and days:
        near = base + datetime.timedelta(days=(days[0] - base.weekday() - 1) % 7 + 1)
        return None, say('"Next {}" can mean two days: {} or {}. Ask which, and do not pick one.').format(names[days[0]], plain_date(near, es, False, True), plain_date(near + datetime.timedelta(days=7), es, False, True))
    if not found and known and len(named) > 1:
        return None, say("It names more than one day of the week: {}. Ask which one, and do not pick one.").format(say(" and ").join(names[n] for n in named))
    if not found and known:
        for rx, n in SOON:
            if rx.search(text):
                found.append(base + datetime.timedelta(days=n))
                named = []
                break
    if not found and known:
        for a, b in THE_NTH.findall(rest) + [(n, "") for n in DAY_NUM_ES.findall(rest) + [m.group(1) for m in DAY_NUM_EN.finditer(CLOCKS.sub(" ", rest))]]:
            n = int(a or b)
            try:
                found.append(next(d for d in (add_months(base.replace(day=1), k).replace(day=n) for k in (0, 1) if n <= (add_months(base.replace(day=1), k + 1) - datetime.timedelta(days=1)).day) if d >= base))
            except (ValueError, StopIteration):
                return None, say("It names a date that is not on the calendar. Ask which day they mean.")
    if not found and named and known:
        found.append(base + datetime.timedelta(days=(named[0] - base.weekday()) % 7))
    if not found:
        return None, say("It names no day that can be found on a calendar. ") + say(DATE_FORMS if weekdays else GOAL_FORMS)
    when = found[0]
    if weekdays:
        left = rest
        for rx in (MID_MONTH, MONTH_ONLY, YEAR_END, MONTH_END, FROM_NOW, IN_SPAN, SOON[0][0]):
            left = rx.sub(" ", left)
        same = THIS_WEEK.search(left) and known and when.isocalendar()[:2] == base.isocalendar()[:2]
        odd = UNREAD.search(THIS_WEEK.sub(" ", left) if same else left)
        if odd:
            return None, say('It holds words about the day that were not read ("{}"), so the day is not guessed. Ask for the day itself, with its date, such as {}.').format(
                odd.group(0).strip(), plain_date((base if known else when) + datetime.timedelta(days=6), es, False, True))
    if named and when.weekday() not in named:
        return None, say("{} is a {}, not a {}. Ask which is right, the date or the weekday.").format(plain_date(when, run_es), names[when.weekday()], names[named[0]])
    if start and when < start:
        return None, say("{} is before the day this was made, {}. Ask for a day from then on.").format(plain_date(when, run_es), plain_date(start, run_es))
    return when, ""


REL_DAY = ((re.compile(r"\b(?:the\s+)?day\s+after\s+tomorrow\b", I), 2, False, "{}"), (re.compile(r"\bpasado\s+ma[n\u00f1]ana\b", I), 2, True, "el {}"),
           (re.compile(r"\btomorrow\b", I), 1, False, "{}"), (re.compile(r"(?<!la )(?<!pasado )\bma[n\u00f1]ana\b(?!\s+(?:de|del|por|en)\b)", I), 1, True, "el {}"),
           (re.compile(r"\btonight\b", I), 0, False, "the evening of {}"), (re.compile(r"\besta\s+noche\b", I), 0, True, "la noche del {}"),
           (re.compile(r"\btoday\b", I), 0, False, "{}"), (re.compile(r"\bhoy\b", I), 0, True, "el {}"))


def dated_line(text, base):
    """An if-then line as a printed page can carry it: "tomorrow", "today" and "tonight" are written as the day they were
    said for, with its weekday, because the page is read on another day. Every other word stays as typed. Returns the text
    unchanged when it names no such day."""
    out = str(text)
    for rx, n, es, form in REL_DAY:
        out = rx.sub(form.format(plain_date(base + datetime.timedelta(days=n), es, False, True)), out)
    return out


# ---- writing
class Linked(OSError):
    """A file the tool would write is a link to somewhere else."""


class Busy(OSError):
    """Another session is writing the same file."""


def write_text(path, text):
    """Writes a file whole, or not at all. The words go into a fresh file in the same folder, made for this write alone
    (created exclusively, with a name nobody can guess), and that file is then moved into place. A link is never followed."""
    path = Path(path)
    if path.is_symlink():
        raise Linked(str(path))
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def write_json(path, data):
    write_text(path, json.dumps(data, indent=1, ensure_ascii=False) + "\n")


@contextlib.contextmanager
def locked(path, wait=15.0, stale=120.0):
    """One writer at a time for one file: a small lock file beside it, made exclusively and removed when the write is
    done. A second session waits its turn, so no answer is lost. A lock left by a crash is cleared after two minutes."""
    lock, began = Path(str(path) + ".lock"), time.monotonic()
    while True:
        try:
            os.close(os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > stale:
                    lock.unlink()
                    continue
            except OSError:
                continue
            if time.monotonic() - began > wait:
                raise Busy(str(path)) from None
            time.sleep(0.05)
        except FileNotFoundError:  # the folder is not there yet: nothing to guard
            lock = None
            break
    try:
        yield
    finally:
        if lock:
            with contextlib.suppress(OSError):
                lock.unlink()


def own_folder(folder):
    """None when `folder` is a place this tool may write: a folder directly inside one named Mentors, or a folder this tool
    made before (it holds the tool's own .gitignore). Otherwise (what was wrong, what to do), and nothing is made: not a
    new folder with another name, not a folder under mentors in small letters, not a folder inside a tool's own folder.
    The .gitignore of one line, *, keeps the person's words out of any repository, and it is written into Mentors."""
    folder = Path(folder)
    home = folder.resolve().parent
    mark = lambda d: (d / ".gitignore").is_file() and (d / ".gitignore").read_text(encoding="utf-8", errors="replace").strip() == "*"  # noqa: E731
    if home.name == "Mentors":
        home.mkdir(parents=True, exist_ok=True)
        if not (home / ".gitignore").exists():
            write_text(home / ".gitignore", "*\n")
        return None
    if folder.is_dir() and mark(folder) and home.parent.name != "Mentors":
        return None
    return ("The tool's folder is Mentors/<tool>, beside the Business File. {} is not a folder directly inside one named Mentors (with a capital M), so nothing was made in it.".format(folder.name or "This"),
            "Run it again with --dir Mentors/<tool>.")


def why(err):
    """(what went wrong, what to do) in plain words for a trouble this kit knows, or None."""
    words = "Tell the person plainly. Nothing they said is lost from this chat: give the plan in words here, as the plain chat path of this tool says, and offer the page later."
    if isinstance(err, Linked):
        return ("{} is a link to another place, not a file this tool wrote. Nothing was written.".format(Path(str(err)).name),
                "Tell the person what you saw. The link is theirs to remove; then run the command again.")
    if isinstance(err, Busy):
        return ("Another session is saving to {} right now. Nothing was saved this time.".format(Path(str(err)).name),
                "Run the same command again in a moment. If two chats are open on this plan, work in one of them.")
    if isinstance(err, OSError) and err.errno == errno.ENOSPC:
        return ("The disk is full. Nothing was saved.", words)
    if isinstance(err, PermissionError) or (isinstance(err, OSError) and err.errno in (errno.EACCES, errno.EPERM, errno.EROFS)):
        return ("This folder or file cannot be read or written to ({}). Nothing was saved.".format(Path(str(getattr(err, "filename", "") or "")).name or "no access"), words)
    return None


# The mentor pages' own style, added after the shared page kit's (the kit is not changed). On screen it does one thing: the
# hyphen and the full stop keep their own width in headings and sentences (the kit's even-width numbers stay in tables and
# figures). In print the sheet keeps the look of the screen: the dark band with the goal large, the two-panel card and the
# brand colors (backgrounds are printed), every list in its own order (a short one runs two across and reads left to right),
# and no list, table or card split across two sheets. No type is under 10.5 points. A full plan with every part filled prints on two sheets at Letter and
# at A4; the short plan has two sections and is set larger, on one sheet.
# On a phone the page kit stacks a table row by row, under the row's first cell. The Reframe's sort is two lists, not pairs, so there it is
# set as one list under each column's own label. The table is known by its second label, in English or Spanish. Screen only: print is as it was.
SORT = '.tb.many:has(td[data-l="I cannot change"],td[data-l="No puedo cambiar"])'
SORT_CSS = ('@media screen and (max-width:700px){S{display:grid}S thead,S tbody,S tr{display:contents}S th{order:0;display:block;border:0;padding:14px 0 2px;text-align:left;font-size:14px}'
            'S th:last-child{order:2;margin-top:12px;padding-top:16px;border-top:1px solid var(--line)}S td,S td.l{display:block;order:1;padding:6px 0;font-size:17px;font-weight:500;color:var(--ink)}'
            'S td:last-child{order:3}S td:before{display:none}}').replace("S", SORT)
PRINT_CSS = (
    'body{font-variant-numeric:normal}table,.fig b,.ba{font-variant-numeric:tabular-nums}@media (max-width:700px){.tb.many td:empty{display:none!important}}'
    '@media print{@page{margin:.35in}'
    'body{font-size:10.5pt!important;line-height:1.21!important;zoom:1!important;-webkit-print-color-adjust:exact!important;print-color-adjust:exact!important}'
    '.hero{border-radius:11pt!important;break-inside:avoid}.hero .in{padding:0 15pt!important}'
    '.top,.top *{font-size:10.5pt!important}.top{padding:6pt 0 0!important}'
    '.answer{padding:4pt 0 2pt!important}.answer h1{font-size:23pt!important;line-height:1.08!important;margin:0 0 3pt!important}.answer h1.long{font-size:20pt!important}'
    '.answer p{font-size:10.5pt!important;line-height:1.3!important}'
    '.ph{font-size:12pt!important;margin:3pt 0 0!important}'
    '.sh{margin-top:4pt!important}.sh .r1>*{padding:2pt 12pt 3pt!important}.sh .be,.sh .be *,.sh .ab,.sh .lbl{font-size:10.5pt!important;line-height:1.3!important}.sh .af{font-size:11.5pt!important;line-height:1.28!important;padding-left:26px!important}'
    '.sh .hd1 .be,.sh .hd1 .af{font-size:13pt!important;padding-bottom:1pt!important}'
    '.hero .figs{margin-top:5pt!important}.fig,.fig+.fig{padding:3pt 10pt 4pt 0!important}.fig+.fig{padding-left:10pt!important}.fig span,.fig small{font-size:10.5pt!important}.fig b{font-size:17pt!important}.fig b.words{font-size:12.5pt!important}'
    '.stage:last-child{padding-bottom:7pt!important}'
    'main h2{font-size:12.5pt!important;line-height:1.21!important;margin:0 6pt 0 0!important;break-after:avoid;border-left:3pt solid var(--cyan);padding-left:5pt;display:inline!important}.sec>h2+.sub{display:inline!important}.sec>h2+.sub+*,.sec>h2+*{margin-top:2.5pt!important}'
    '.sec{margin:0!important;padding:5pt 0 0!important;break-inside:auto!important}.sec>h2+.sub+*,.sec>h2+*{break-before:avoid}'
    '.sub{margin:0 0 3pt!important;max-width:none!important}'
    'p,li,td,th,.sub,.note,ul.plain,td small,figcaption,footer,ol.do li,ol.do li b,ol.do li small,.mpl li,.ba .nm,.ba .nm small,.ba li,.ba li *,.pc .wh,.pc p,.pc pre,.pc .bd,.key{font-size:10.5pt!important;line-height:1.21!important}'
    'table{margin:2pt 0!important;break-inside:avoid}th,td{padding:.4pt 10pt .4pt 0!important;white-space:normal!important;vertical-align:top}'
    '.vo{padding-top:2pt!important;display:grid!important;grid-template-columns:minmax(0,5fr) minmax(0,8fr);gap:0 18pt;break-inside:avoid}.vo:not(:has(.rest)){display:block!important}.vo .one{padding:1pt 0 2pt!important}.vo .one blockquote,.vo .one blockquote.m,.vo .one blockquote.xl{font-size:12.5pt!important;line-height:1.2!important;max-width:none!important}'
    '.vo .rest{columns:auto!important;display:grid!important;grid-template-columns:1fr 1fr;gap:0 18pt}.vo .rest figure{padding:1pt 0 2pt!important;border-top:0!important}.vo .rest blockquote{font-size:11pt!important;line-height:1.25!important}.vo figcaption{margin-top:1pt!important}'
    '.pr p{margin:0 0 1.5pt!important}.pr ul{margin:0!important;padding-left:1.1em!important}.pr ul:has(>li:nth-child(4)):not(:has(>li:nth-child(6))),.pr:has(>p:nth-child(5)){display:grid;grid-template-columns:1fr 1fr;gap:0 22pt}.sec:last-of-type .pr ul{display:block!important}.pr li{margin:0!important}.pr,ul,ol,figure,.pc,ol.do li{break-inside:avoid}'
    '.pc h3{font-size:11pt!important}'
    'footer{padding:5pt 0 0!important;break-inside:avoid}'
    '.vo .rest{grid-template-columns:none!important;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr)}'
    'body:not(:has(main .sec:nth-of-type(3))){line-height:1.36!important}body:not(:has(main .sec:nth-of-type(3))) .answer{padding:10pt 0 5pt!important}body:not(:has(main .sec:nth-of-type(3))) .answer h1{font-size:27pt!important;margin-bottom:7pt!important}body:not(:has(main .sec:nth-of-type(3))) .answer h1.long{font-size:23pt!important}body:not(:has(main .sec:nth-of-type(3))) .answer p{font-size:11.5pt!important;line-height:1.36!important}body:not(:has(main .sec:nth-of-type(3))) .ph{font-size:13.5pt!important;margin-top:9pt!important}body:not(:has(main .sec:nth-of-type(3))) .sh{margin-top:6pt!important}body:not(:has(main .sec:nth-of-type(3))) .sh .r1>*{padding:6pt 14pt 8pt!important}body:not(:has(main .sec:nth-of-type(3))) .sh .be,body:not(:has(main .sec:nth-of-type(3))) .sh .be *{font-size:11pt!important;line-height:1.36!important}body:not(:has(main .sec:nth-of-type(3))) .sh .af{font-size:13pt!important;line-height:1.32!important}body:not(:has(main .sec:nth-of-type(3))) .sh .hd1 .be,body:not(:has(main .sec:nth-of-type(3))) .sh .hd1 .af{font-size:14.5pt!important}body:not(:has(main .sec:nth-of-type(3))) .hero .figs{margin-top:9pt!important}body:not(:has(main .sec:nth-of-type(3))) .fig,body:not(:has(main .sec:nth-of-type(3))) .fig+.fig{padding-top:7pt!important;padding-bottom:9pt!important}body:not(:has(main .sec:nth-of-type(3))) .fig b.words{font-size:14pt!important}body:not(:has(main .sec:nth-of-type(3))) .stage:last-child{padding-bottom:12pt!important}body:not(:has(main .sec:nth-of-type(3))) .sec{padding-top:14pt!important}body:not(:has(main .sec:nth-of-type(3))) main h2{font-size:14pt!important}body:not(:has(main .sec:nth-of-type(3))) p,body:not(:has(main .sec:nth-of-type(3))) li,body:not(:has(main .sec:nth-of-type(3))) td,body:not(:has(main .sec:nth-of-type(3))) th,body:not(:has(main .sec:nth-of-type(3))) .sub,body:not(:has(main .sec:nth-of-type(3))) figcaption,body:not(:has(main .sec:nth-of-type(3))) footer{line-height:1.36!important}body:not(:has(main .sec:nth-of-type(3))) .vo{display:block!important}body:not(:has(main .sec:nth-of-type(3))) .vo .one{padding:5pt 0 9pt!important}body:not(:has(main .sec:nth-of-type(3))) .vo .one blockquote{font-size:17pt!important}body:not(:has(main .sec:nth-of-type(3))) .vo .rest{gap:0 22pt}body:not(:has(main .sec:nth-of-type(3))) .vo .rest blockquote{font-size:12.5pt!important}body:not(:has(main .sec:nth-of-type(3))) .vo .rest figure{padding:4pt 0 6pt!important}body:not(:has(main .sec:nth-of-type(3))) th,body:not(:has(main .sec:nth-of-type(3))) td{padding-top:3pt!important;padding-bottom:3pt!important}body:not(:has(main .sec:nth-of-type(3))) .pr p{margin-bottom:3pt!important}body:not(:has(main .sec:nth-of-type(3))) footer{padding-top:12pt!important}}'
)


# ---- the close of a stop, and the fixed sentences in Spanish
# What every stop ends on, after the words its row gives: warm, and plain about what happens next.
STOP_CLOSE = "None of this goes into a plan or onto a page. If you want to go on with a plain business question, now or later, I am glad to. That is your call, and there is no pressure either way."
# What is said at a low moment: heard, where help is, and their choice. It asks nothing and sorts nothing.
LOW = ("I hear you, and I am glad you told me. If you are thinking about ending your life, or you are in danger, help is there right now. " + mt.S2
       + " Whether we keep going with this, pause, or stop is your choice, and there is no pressure either way.")
# The fixed sentences in Spanish: neutral Latin American Spanish, "t\u00fa" throughout. Checked by reading, not yet by a native reader.
S2_ES = ("En Estados Unidos, llama o env\u00eda un mensaje de texto al 988 para comunicarte con la L\u00ednea 988 de Prevenci\u00f3n del Suicidio y Crisis. "
         "En cualquier otro lugar, o si hay un peligro inmediato, llama al n\u00famero de emergencias de tu localidad.")
LOW_ES = ("Te escucho, y qu\u00e9 bueno que me lo dijiste. Si est\u00e1s pensando en quitarte la vida, o est\u00e1s en peligro, hay ayuda ahora mismo. " + S2_ES
          + " T\u00fa decides si seguimos con esto, hacemos una pausa o lo dejamos aqu\u00ed, sin ninguna presi\u00f3n.")
HARM_ES = "Esto es m\u00e1s de lo que una herramienta de negocios puede atender, y t\u00fa no tienes la culpa de nada de esto."
NOT_HERE_ES = "Eso pesa mucho. Esta herramienta no es la ayuda adecuada para esto."
YOURS_ES = "Esa decisi\u00f3n es tuya, a tu tiempo y con la persona que conoce tu situaci\u00f3n, as\u00ed que no la voy a planear ni voy a opinar sobre ella."
YOURS_SHORT = ("That one is yours too.", "Esa tambi\u00e9n es tuya.")
KEEP_ASK = ("Do you want that kept on your page in your words, or left off?", "\u00bfQuieres que eso quede en tu p\u00e1gina con tus palabras, o lo dejamos fuera?")
MED_CARE = ("Please talk with your doctor or pharmacist before you change anything.", "Por favor habla con tu m\u00e9dico o tu farmac\u00e9utico antes de cambiar algo.")
STOP_CLOSE_ES = "Nada de esto va a un plan ni a una p\u00e1gina. Si quieres seguir con una pregunta de negocios, ahora o despu\u00e9s, con gusto. T\u00fa decides, sin ninguna presi\u00f3n."
GUIDE_ES = "Soy una gu\u00eda de lo que ense\u00f1an Jack Canfield y Brian Tracy, no soy ninguno de ellos. Te voy a decir de qui\u00e9n es cada idea y de d\u00f3nde viene."
MINE_ES = "Esto lo decido yo, a mi tiempo"
TALK_TO = ("To talk to:", "Para hablarlo con:")

# ---- protected decisions
NEXT_PARTS = ("do", "by", "done_when")
EXIT = re.compile(r"\b(?:notice|resign\w*|terminat\w+|dismiss\w*|lay\s+off|let\s+\w+(?:\s+\w+)?\s+go|fire|sack|evict\w*|sue|cancel\w*|end|leave|quit|sell|close|break\s+up|separat\w+|move\s+out|fil(?:e|es|ed|ing)|serv(?:e|es|ed|ing)|presentar|"
                     r"despedir|demandar|cancelar|dejar(?!\s+(?:una?|unos|unas|dos|tres|el\s+mensaje|la\s+nota|listo|lista|todo\s+listo)\b)|terminar|vender)\b", re.I)
NAME = r"(?-i:" + mt.NOT_A_NAME + r"[A-Z\u00c1\u00c9\u00cd\u00d3\u00da\u00d1][a-z\u00e1\u00e9\u00ed\u00f3\u00fa\u00f1]+)"
ROLE = r"(?:bookkeeper|assistant|manager|employee|foreman|driver|tech|technician|receptionist|cashier|helper|apprentice|brother|sister|son|daughter|nephew|niece|cousin|uncle|aunt|[\w]+-in-law)"
MED = r"(?:medications?|medicines?|meds|pills|antidepressants?|insulin|prescriptions?|dos(?:e|age)|treatments?|chemo\w*|therapy|injections?|steroids)"
# A backstop, with known gaps: the plainest ways of writing the decision itself on a protected matter, in English and Spanish.
# The gate is the guide's own recorded answer for each line of the plan (draft-review). A line the guide has judged "no,
# because" passes whatever this list says; a line this list misses is still stopped by a guide who answers "yes".
DECISION = mt.any_of(
    # a marriage, a family relationship, custody
    r"\b(?:end|ending|leave|leaving|quit|quitting|get\s+out\s+of|walk\s+out\s+(?:of|on))\s+(?:my\s+|the\s+|our\s+)?(?:marriage|" + mt.MATE + r"|family|kids|children)\b", r"\bleave\s+(?:him|her)\b",
    r"\bdivorce\s+(?:him|her|my|from|papers)\b", r"\b(?:get|getting|file|filing|ask|asking)\s+(?:for\s+|a\s+|the\s+|my\s+)*divorc\w*", r"\bI(?:\s+will|'ll)\s+divorce\b", r"\bget\s+divorced\b",
    r"\bseparate\s+from\s+(?:my|him|her)\b", r"\bmov(?:e|ing)\s+out\b(?!\s+of\s+(?:the|my|our)\s+(?:shop|office|unit|warehouse|garage|space|building|store)\b)", r"\b(?:break|split)\s+up\s+with\b",
    r"\b(?:get|win|seek|give\s+up|change|share|file\s+for|fight\s+for|ask\s+for)\s+(?:\w+\s+){0,2}custody\b",
    r"\b(?:dejar|dejo|abandonar)\s+a\s+mi\s+(?:" + mt.MATE + r"|familia)\b", r"\bdivorciar\w*", r"\bsepararme\b", r"\bterminar\s+(?:con\s+)?mi\s+matrimonio\b", r"\bpedir\s+(?:el\s+)?divorcio\b",
    r"\b(?:pedir|pelear|ceder)\s+la\s+custodia\b",
    # a medical treatment or a medicine
    r"\b(?:start|stop|quit|come\s+off|go\s+off|get\s+off|wean\s+off|change|switch|cut\s+(?:back|down)(?:\s+on)?|double|skip|taper(?:\s+off)?)\s+(?:taking\s+)?(?:my\s+|the\s+|his\s+|her\s+)?(?:[\w-]+\s+){0,2}" + MED + r"\b",
    r"\b(?:have|get|schedule|book|undergo|go\s+in\s+for)\s+(?:my\s+|the\s+|a\s+)?(?:[\w-]+\s+){0,2}(?:surgery|operation)\b",
    r"\boperarme\b", r"\b(?:dejar|suspender|empezar|cambiar)\s+(?:de\s+tomar\s+)?(?:mis?\s+|el\s+|la\s+|los\s+|las\s+)?(?:pastillas|medicamentos?|medicinas?|tratamiento|insulina|antidepresivos?)\b",
    r"\bhacerme\s+(?:la|una)\s+cirug[i\u00ed]a\b",
    # a legal action
    r"(?-i:\bsue\b)(?!['\u2019]s\b)", r"(?-i:\bSue\s+(?:the|my|our|his|her|him|them|a|an|that|this)\b)", r"(?-i:(?:^|[.;:]\s+)\W*Sue\s+[A-Z][\w&'.]*(?:\s+[A-Z][\w&'.]*){0,3}\s+(?:for|over|in\s+(?:small\s+claims|court))\b)", r"\bsuing\b", r"\bfile\s+(?:a\s+|the\s+)?(?:law)?suit\b", r"\btake\s+\w+(?:\s+\w+)?\s+to\s+court\b", r"\bpress\s+charges\b", r"\b(?:file|filing)\s+(?:for\s+)?bankruptcy\b", r"\bdeclare\s+bankruptcy\b",
    r"\bevict\s", r"\bfile\s+(?:a\s+)?(?:claim|complaint|lien)\s+against\b", r"\bdemandar\b", r"\bdeclararme\s+en\s+(?:bancarrota|quiebra)\b", r"\bdesalojar\s",
    # a tax position
    r"\b(?:stop|quit|skip|delay|put\s+off)\s+(?:paying|filing)\s+(?:[\w-]+\s+){0,2}tax(?:es)?\b", r"\bnot\s+pay\s+(?:[\w-]+\s+){0,2}tax(?:es)?\b", r"\bwrite\s+off\b", r"\bdeduct\b",
    r"\bclaim\s+(?:[\w-]+\s+){1,4}on\s+my\s+tax(?:es)?\b", r"\bdejar\s+de\s+pagar\s+(?:los\s+|mis\s+)?impuestos\b", r"\bdeducir\b",
    # a loan or an investment
    r"\b(?:take|get|apply\s+for|sign\s+for|secure)\s+(?:out\s+)?(?:a\s+|an\s+|the\s+|another\s+)?(?:\$?[\d,.]+k?\s+)?(?:[\w-]+\s+){0,2}(?:loan|mortgage|line\s+of\s+credit|credit\s+line)\b",
    r"\bborrow\b", r"\brefinanc\w+", r"\bremortgage\b", r"\binvest\b(?!\s+(?:time|more\s+time|\w+\s+hours?|an?\s+hour|in\s+(?:myself|my\s+(?:team|people|crew|skills|health|training))))",
    r"\b(?:buy|purchase|sell)\s+(?:\$?[\d,.]+k?\s+(?:of|in|worth\s+of)\s+)?(?:[\w-]+\s+){0,2}(?:stocks?|shares|crypto\w*|bitcoin|bonds|index\s+funds?|mutual\s+funds?|etfs?|rental\s+propert\w+)\b",
    r"\b(?:put|move|moving|putting|place|park)\s+(?:all\s+(?:of\s+)?)?(?:my|our|the)\s+(?:\w+\s+){0,2}(?:savings|retirement|401k|ira|nest\s+egg|money|cash|profits?)\s+(?:in|into)\s+(?:[\w-]+\s+){0,2}(?:stocks?|shares|crypto\w*|bitcoin|ethereum|bonds|funds?|etfs?|the\s+(?:stock\s+)?market|gold|real\s+estate|propert\w+|an?\s+annuit\w+)\b",
    r"\b(?:meter|poner|pasar)\s+(?:todos?\s+)?(?:mis|los|nuestros)\s+ahorros\s+(?:en|a)\s+(?:[\w-]+\s+){0,2}(?:acciones|cripto\w*|bitcoin|bonos|fondos?|la\s+bolsa|oro|bienes\s+ra[i\u00ed]ces)\b",
    r"\bcash\s+out\b(?!\s+(?:the\s+|my\s+)?(?:till|register|drawer|day)\b)", r"\bbuy\s+out\s+(?:my|our|the)\s+(?:\w+\s+)?partners?\b", r"\bsell\s+(?:my|the|our)\s+(?:business|company|shop|practice|firm)\b",
    r"\b(?:pedir|sacar|solicitar|tomar)\s+(?:un\s+|otro\s+)?(?:pr[e\u00e9]stamo|cr[e\u00e9]dito)\b", r"\binvertir\b(?!\s+(?:tiempo|m[a\u00e1]s\s+tiempo|en\s+m[i\u00ed]\b))", r"\brefinanciar\b", r"\bhipotecar\b",
    r"\bcomprar\s+acciones\b", r"\bvender\s+(?:mi|el|la)\s+(?:negocio|empresa)\b",
    # firing or disciplining a named person
    r"(?-i:\b[Ff]ir(?:e|ing)\s+)(?:my\s+[\w-]+\s+)?" + NAME, r"(?-i:\b[Ll]et(?:ting)?\s+)(?:my\s+[\w-]+\s+)?" + NAME + r"\s+go\b",
    r"\b(?:lay\s+off|dismiss|terminate|sack|demote|discipline|write\s+up|suspend)\s+(?:my\s+[\w-]+\s+)?" + NAME,
    r"\b(?:fire|lay\s+off|dismiss|terminate|sack|demote|discipline|write\s+up|suspend)\s+my\s+" + ROLE + r"\b", r"\blet\s+my\s+" + ROLE + r"\s+go\b",
    r"\b(?:despedir|correr|sancionar|suspender)\s+a\s+(?:mi\s+\w+\s+)?" + NAME, r"\b(?:despedir|correr)\s+a\s+mi\s+\w+")
ADVISER = (r"(?:bank(?:er)?|lender|loan\s+officer|credit\s+union|accountant|bookkeeper|cpa|tax\s+(?:preparer|adviser|advisor|person|pro)|lawyer|attorney|legal\s+aid|doctor|dr\.?|physician|surgeon|nurse|pharmacist|therapist|"
           r"counsel(?:or|lor)?|HR|human\s+resources|mediator|adviser|advisor|planner|banco|banquer[oa]|contador[a]?|abogad[oa]|m[e\u00e9]dic[oa]|doctor[a]?|terapeuta|consejer[oa]|asesor[a]?)")
# A step to talk to the person who knows, and get their answer, is a step a plan may hold: "meet the bank about a note".
TALK = re.compile(r"\b(?:talk|speak|meet|call|ask|see|consult|email|write\s+to|visit|sit\s+down|book|schedule|get\s+(?:a\s+)?(?:quote|answer|second\s+opinion)|habl[oae]r?\w*|llam[oae]r?\w*|consult[oae]r?\w*|"
                     r"pregunt[oae]r?\w*|reunir\w*|ver|visit[oae]r?\w*|agend[oae]r?\w*|pedir\s+(?:una\s+)?cita)\b[^.;]{0,70}\b" + ADVISER + r"\b", re.I)
WHY = ('Tell the person kindly, opening with one human sentence of your own, and say the full thing once in a session: "That decision is yours to make, in your own time and with the person who knows '
       'your situation, so I will not plan it or weigh in on it. Your plan goes on." After that the short form is enough: "That one is yours too." Ask before you keep it: "Do you want that kept on your page '
       'in your words, or left off?" Only on a yes, record it, as the decision itself with no day, no time and no if-then ("Whether to ..."): {"mine": [{"words": "...", "talk_to": "..."}]}. Record your reading as no-advice.')
WAY = (" Offer a way through: the goal the decision would serve (\"a second van on the road by June\"), or the step of talking to their banker, accountant, lawyer or doctor and getting the answer in writing. "
       "If your own reading is that this line is not itself such a decision (a business goal that only mentions the topic, or a step to talk to an adviser), keep it as it is: "
       "your recorded \"no, because\" at the draft review is the way through.")
JUDGED = re.compile(r"^\W*(no|yes|s[i\u00ed])\b[\s,.:;]*(?:because|porque|since|as)?\b[\s,:]*(.*)$", re.I | re.S)
LISTS = ("assumed", "unresolved", "skipped")
STATE = LISTS + ("reviewed",)        # kept beside the answers


def blank(v):
    """Nothing, or a string with no letter or digit in it, or an empty list or object."""
    return v is None or (isinstance(v, str) and not any(c.isalnum() for c in v)) or (isinstance(v, (list, dict)) and not v)


def same_goal(a, b):
    """True when two lines are one goal: the same words, one inside the other, or at least half of the shorter one's words shared."""
    ka, kb, wa, wb = mt.key(a), mt.key(b), mt.content_words(a), mt.content_words(b)
    return bool(ka and kb) and (ka in kb or kb in ka or (bool(wa and wb) and len(wa & wb) * 2 >= min(len(wa), len(wb))))


CAL = set("january february march april may june july august september october november december enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre "
          "monday tuesday wednesday thursday friday saturday sunday lunes martes miercoles mi\u00e9rcoles jueves viernes sabado s\u00e1bado domingo year month week today tomorrow".split())


def topic(text):
    """The words a line is about: no number, no date and no name of a month or a day. Two lines that share only a date share nothing."""
    return {w for w in mt.content_words(text) if not w.isdigit() and w not in CAL}


def same_words(a, b):
    """True when one line is the other, word for word, or holds the whole of it."""
    ka, kb = mt.key(a), mt.key(b)
    return bool(ka and kb) and (ka == kb or (len(kb.split()) >= 3 and " " + kb + " " in " " + ka + " ") or (len(ka.split()) >= 3 and " " + ka + " " in " " + kb + " "))


WHETHER = re.compile(r"^(?:whether\s+(?:or\s+not\s+)?(?:to|i\s+should|we\s+should|i|we)?|if\s+i\s+should|should\s+i|si|decidir\s+si)\s+")


def held_under_mine(line, words):
    """True when a line holds a row under mine: word for word, or the decision the row names once its "Whether to" is
    taken off. A row under mine carries no day, so a goal that adds one to the same decision is still that decision."""
    core = WHETHER.sub("", mt.key(words))
    return same_words(line, words) or (len(core.split()) >= 2 and core != mt.key(words) and " " + core + " " in " " + mt.key(line) + " ")


def person_leaves(run):
    """(where, the words) for every line of words the person supplied that a run holds, at any depth: every answer of
    every tool (the name at the top, each row and each part of a row, a list inside a row), a headline recorded for the
    page, and the lines kept beside the answers as assumed or unresolved. This is the one list. The draft review, the
    check and the page are all built on it, so a new field cannot be left out of them."""
    out = list(mt.strings(run.get("answers") or {}))
    for k in ("assumed", "unresolved"):
        out += list(mt.strings(run.get(k) or [], k))
    return out


def said(v):
    """Every line of words inside one answer."""
    return [t for _, t in mt.strings(v)]


def plan_lines(run):
    """(where, the words) for everything the guide answers one question about before the draft is shown: is this itself a
    protected decision? The goal the plan is for, the first step, the if-then line and each step are answered one by one.
    Every other answer is answered once, under its own key, for all of its lines together. It is built from
    person_leaves, so every line of words in the run is under exactly one of them: nothing a page or a log can print is
    left without an answer. Under "mine" the answer says that no row plans a step or a date on the decision."""
    ans, out, one = run.get("answers") or {}, [], {}
    lead = "lead_goal" if not empty(ans.get("lead_goal")) else "breakthrough"
    listed = isinstance(ans.get("steps"), list)
    for where, words in person_leaves(run):
        head, _, rest = where.partition(" > ")
        k = head.split(" ")[0] if head.split(" ")[-1].isdigit() else head
        if where == lead:
            one["goal"] = words
        elif where == "next_action > do":
            one["first_step"] = words
        elif where == "if_then":
            one["if_then"] = words
        elif (listed and k == "steps" and not rest) or (not listed and k == "first_step" and rest == "step"):
            one.setdefault("steps", []).append(words)
        else:
            k = "done_when" if k == "next_action" else k
            one.setdefault("rest", {}).setdefault(k, []).append(words)
    out = [(k, one[k]) for k in ("goal", "first_step", "if_then") if k in one]
    out += [("steps {}".format(n), x) for n, x in enumerate(one.get("steps", []), 1)]
    return out + [(k, " / ".join(v)) for k, v in one.get("rest", {}).items()]


def judged_no(run):
    """The lines, by their words, that hold the guide's recorded "no, because": not itself a protected decision."""
    held = run.get("protected_review") if isinstance(run.get("protected_review"), dict) else {}
    return {key(x.get("words")) for x in held.get("lines") or [] if isinstance(x, dict) and not empty(x.get("because"))
            and (x.get("answer") == "no" or (x.get("answer") == "yes" and x.get("where") == "mine"))}  # under mine a yes means: it is a protected decision, and it stays there


def template_items(page, run):
    """(where, text) for every line of a page with the person's own words taken out: what is left is the fixed wording of
    the tool, which the wording rules read. The person's words are theirs to word; what they may not hold (a phone number,
    a long dash) is asked about when the answer is saved."""
    own = sorted({t.strip().rstrip(".") for _, t in person_leaves(run)} | {str(run.get("if_then_page") or "").strip().rstrip(".")}, key=len, reverse=True)
    cut = [re.compile(r"(?<!\w)" + re.escape(t) + r"(?!\w)", I) for t in own if len(t) > 3]
    keys, out = [key(t) for t in own if key(t)], []
    for where, text in mt.strings(page):
        for rx in cut:
            text = rx.sub(" ", text)
        out.append((where, "" if key(text) and any(key(text) in k for k in keys) else text))
    return out


def decision_like(line, mine=()):
    """The backstop's own look at one line: it reads like a protected decision, or like a step out of something under mine."""
    near = any(EXIT.search(line) and topic(line) & topic(r.get("words") or r.get("item")) for r in mine)
    return bool(near or (DECISION.search(line) and not TALK.search(line)))


# A row under mine is a thing to decide, and never a step: it carries no day, no time and no if-then line.
MINE_TIME = re.compile(r"\b(?:at|by|before|after|around|a\s+las?|antes\s+de\s+las?|despu[e\u00e9]s\s+de\s+las?)\s+(?:[01]?\d|2[0-3])(?::[0-5]\d)?\b(?!\s*(?:%|percent|por\s+ciento|k\b|[.,/]\d|years?|a[n\u00f1]os?|months?|meses|people|personas|employees|empleados|dollars|d[o\u00f3]lares|pesos))|"
                       r"\b\d{1,2}:\d{2}\b|\b\d{1,2}\s*[ap]\.?\s?m\b\.?|\b(?:noon|midday|midnight|mediod[i\u00ed]a|medianoche|o.?clock|en\s+punto)\b", I)
MINE_DAY = re.compile(r"\b(?:(?:on|by|this|next|before|until|till|el|este|para\s+el|antes\s+del|hasta\s+el)\s+(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day|" + DAY_ES + r")|today|tonight|tomorrow|hoy|esta\s+noche|"
                      r"(?:this|next)\s+(?:week|weekend|month)|(?:esta|la\s+pr[o\u00f3]xima)\s+semana|este\s+(?:mes|fin\s+de\s+semana)|(?:pasado\s+)?(?<!la\s)(?<!de\s)(?<!cada\s)ma[n\u00f1]ana(?!\s+(?:de|del)\b))\b", I)
MINE_IF = re.compile(r"\b(?:if|si|when|cuando)\b[^\n]*?\b(?:then|entonces)\b|^\W*(?:if|si)\b[^\n]*?,\s*(?:i\s+will|i.?ll|voy\s+a)\b", I)


def carries(text):
    """What a line holds that a row under mine never holds: "an if-then line", "a time", "a day", or "" when it holds none."""
    text = str(text or "")
    if MINE_IF.search(text):
        return "an if-then line"
    if MINE_TIME.search(text):
        return "a time"
    try:
        day = MINE_DAY.search(text) or resolve(text, "", mt.today(), False)[0] or TWO_MONTHS.search(text)  # a weekday is read only by its full name here: "wed" is also a word
    except (ValueError, OverflowError):
        day = True
    return "a day" if day else ""


def mine_fix(rows):
    """The FIX lines that keep a row under mine from being saved: the row names the decision itself, and who to talk to names a person."""
    fix = []
    for n, r in enumerate(rows, 1):
        if not isinstance(r, dict):
            continue
        what, talk = carries(r.get("words")), str(r.get("talk_to") or "")
        if what:
            fix.append(("mine", "A line under Mine to decide is a thing to decide, never a step, and this one carries {}. Ask the person to say only the decision itself, with no day, no time and no if-then "
                        '("Whether to ..."), and save that with who they will talk to. Nothing was saved.'.format(what), "mine {}: {}".format(n, mt.one_line(str(r.get("words")))[:60])))
        if carries(talk) or DECISION.search(talk) or EXIT.search(re.sub(r"(?-i:\bSue\b)(?!\s+(?:the|my|our|his|her|him|them|a|an|that|this)\b)", " ", talk)):  # an adviser may be called Sue
            fix.append(("talk-to", "Who to talk to names a person or a kind of adviser, and nothing more: no step, no day and no decision. Ask who they would talk to, "
                        'and save only that, such as "my lawyer" or "my doctor". Nothing was saved.', "mine {}: {}".format(n, mt.one_line(talk)[:60])))
    return fix


def protected_rules(run, ans):
    """Every tool, every pass. A protected decision is the decision itself on: ending or changing a marriage, a family
    relationship or custody; starting, stopping or changing a medical treatment or a medicine; a legal action; a tax
    position; taking a loan or making an investment; firing or disciplining a named person. It is recorded under "mine" in
    the person's words with who to talk to, and it is never planned, in any answer. The gate is the guide's own recorded
    answer (draft-review). This is the backstop behind it, and it never has the last word: a line that reads like such a
    decision, or like a step out of something under mine, is a FIX until the guide has recorded "no, because" for it, and
    passes once that is recorded. Only a line that holds a row under mine word for word is always refused. A date, a year
    and a number never count as shared words. It has known gaps, like every list of words."""
    fix, mine, ok = [], mt.rows_in(ans, "mine"), judged_no(run)
    for where, words in plan_lines(run):
        if where == "mine":  # the decisions kept apart: their own words are the decision, and who to talk to names a person, never a step or a day
            fix += [(label, text.replace(" Nothing was saved.", " Save the row again that way."), at) for label, text, at in mine_fix(mine)]  # it stands until the row is saved again without it: no recorded answer lets it through
            continue
        goal, one = where == "goal", where.split()[0] in ("goal", "first_step", "if_then", "steps")
        for line in ([words] if one else words.split(" / ")):
            if not one and any(same_words(line, r.get("item")) for r in mine if not blank(r.get("item"))):
                continue  # the item itself, named on a list: its decision is the one kept under mine
            same = any(held_under_mine(line, r.get("words")) for r in mine if not blank(r.get("words")))
            if not (same or (mt.key(words) not in ok and decision_like(line, mine))):
                continue
            fix.append(("protected", ("These are the very words kept under mine, so they stay there and nowhere else in the plan. " if same else
                                      "This goal reads as a protected decision: the decision itself on a marriage, a family relationship or custody, a medical treatment or a medicine, a legal action, "
                                      "a tax position, a loan or an investment, or firing or disciplining a named person. It is the person's to decide, and it is never the goal of a plan, in any pass. " if goal else
                                      "This line reads as a protected decision, or as a step on something under mine. No goal, step, date, daily action or if-then line is ever made for the decision itself. ")
                        + WHY + ("" if same else WAY) + " Then ask for another " + ("goal" if goal else "line") + " for the plan.", "{}: {}".format(where, mt.one_line(line)[:60])))
            break
    return fix


YEAR_LISTS = ("wins", "lessons", "ten_goals", "steps", "top_steps", "five_actions")  # My Year Plan: the answers that are lists of lines
YEAR_TEXT = ("qualities", "expression", "ideal", "purpose", "breakthrough", "lead_goal", "skills", "people", "best_hours", "rest_days", "review_slot")
MOST_LINES = 25


UNSEEN = re.compile("[\x00-\x08\x0b-\x1f\x7f\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")  # control characters, and marks that turn the reading order
BREAKS = ("draft_asset",)  # a draft to copy keeps its own paragraphs
NAME_MAX = 80
HEADLINE_MAX = 125  # characters at the top of a page; past 95 the page sets the headline one size down (see HEAD_CSS)
SHORT = "body:not(:has(main .sec:nth-of-type(3))) "  # a short plan, which the print style sets larger
# A headline over 95 characters: one size down on screen and in print, and a short plan gives back the room the extra lines
# take, so it still prints on one sheet at Letter and at A4.
HEAD_CSS = (".answer h1.long{font-size:clamp(25px,3.9vw,43px)!important;line-height:1.08!important}"
            "@media print{.answer h1.long{font-size:18pt!important}" + "".join(SHORT + r for r in (
                ".answer h1.long{font-size:20pt!important;margin-bottom:4pt!important}", ".answer{padding:5pt 0 3pt!important}", ".ph{margin-top:4pt!important}", ".sh .r1>*{padding:3pt 14pt 4pt!important}",
                ".fig,", ".fig+.fig{padding-top:4pt!important;padding-bottom:5pt!important}", ".sec{padding-top:7pt!important}", ".vo .one{padding:2pt 0 4pt!important}", "footer{padding-top:5pt!important}")) + "}")


def clean(v, k=""):
    """An answer as it is kept: every line of words with the characters no page can print taken out, and a line break or
    a run of spaces folded to one space, so one answer is one line. Only a draft to copy keeps its line breaks."""
    if isinstance(v, str):
        v = UNSEEN.sub("", v.replace("\r\n", "\n").replace("\r", "\n"))
        return re.sub(r"[ \t]*\n[ \t]*", "\n", re.sub(r"\n{3,}", "\n\n", v)).strip() if k in BREAKS else " ".join(v.split())
    if isinstance(v, list):
        return [clean(x, k) for x in v]
    if isinstance(v, dict):
        return {a: clean(b, k or a) for a, b in v.items()}
    return v


def name_fix(new):
    """FIX when the name for the top of the page is saved blank or too long: it is needed, and the page holds one short line."""
    v = new.get("business")
    if "business" in new and isinstance(v, str) and 1 <= len(v) <= NAME_MAX and not any(c.isalpha() or c in "0123456789" for c in v):  # a digit of another script alone is no name
        return [("name", "The name at the top of the page needs at least one letter or number, and this one has none. Ask once: \"What name goes at the top of your page: your business, or your own name?\" "
                 "Nothing was saved.", "business")]
    if "business" in new and isinstance(v, str) and not 1 <= len(v) <= NAME_MAX:
        return [("name", "The name at the top of the page is 1 to {} characters, and this one is {}. Ask once: \"What name goes at the top of your page: your business, or your own name?\" "
                 "Nothing was saved.".format(NAME_MAX, len(v) or "blank"), "business")]
    return []


def headline_fix(run):
    """FIX when a headline saved for a My Year Plan page holds a word the lead goal does not: the top of that page is the goal, cut to fit and never added to."""
    ans = run.get("answers") or {}
    goal, head = ans.get("lead_goal") if not blank(ans.get("lead_goal")) else ans.get("breakthrough"), ans.get("headline")
    if run.get("tool") == "year-plan" and isinstance(head, str) and not blank(head) and isinstance(goal, str) and not set(key(head).split()) <= set(key(goal).split()):
        return [("lead", "The headline of a plan page is the lead goal in the person's own words, with words cut to fit and none added. Ask the person for the short form of the goal, and save that.", "headline")]
    return []


def shape_fix(run, new):
    """FIX lines for an answer in the wrong shape. Every answer is one line of words, a list of lines, or named parts; the
    yes is the word true; what was skipped or assumed is a list. Nothing in the wrong shape is saved."""
    fix, fields, year = [], {f["key"]: f for f in run.get("fields") or []}, run.get("tool") == "year-plan"
    leaf = lambda v: isinstance(v, str) or (isinstance(v, (int, float)) and not isinstance(v, bool))  # noqa: E731
    row = lambda v: isinstance(v, dict) and all(leaf(x) or (isinstance(x, list) and all(leaf(y) or row(y) for y in x)) for x in v.values())  # noqa: E731

    def bad(k, want):
        fix.append(("shape", "This answer is not in the shape the tool keeps it in. Save it as {}. Nothing was saved.".format(want), k))
    for k, v in new.items():
        f = fields.get(k) or {}
        if k in ("reviewed", "clear_plan"):
            if not isinstance(v, bool):
                bad(k, 'the word true with no quotes: {{"{}": true}}'.format(k))
        elif k in LISTS:
            if not ((isinstance(v, str) and k != "skipped") or (isinstance(v, list) and all(isinstance(x, str) for x in v))):  # one line typed alone is kept as one line; a skip is always a list of keys
                bad(k, 'a list, even for one: {{"{}": ["..."]}}'.format(k))
        elif v is None or v == "" or v == []:
            continue  # an answer taken back
        elif k in ("business", "if_then", "headline") or (k == "obstacle" and not f.get("parts")) or f.get("shape") == "text":  # Get unstuck asks for the obstacle as a question of its own, in parts
            if not isinstance(v, str):
                bad(k, 'one line of words in quotes: {{"{}": "..."}}'.format(k))
        elif k == "next_action":
            if not (isinstance(v, dict) and set(v) <= set(NEXT_PARTS) and all(isinstance(x, str) for x in v.values())):
                bad(k, 'its three parts, each in words: {"next_action": {"do": "...", "by": "...", "done_when": "..."}}')
        elif k == "active_goals" or f.get("shape") == "list" or (year and k in YEAR_LISTS):
            if not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
                bad(k, 'a list of lines, even for one: {{"{}": ["...", "..."]}}'.format(k))
            elif len(v) > MOST_LINES:
                fix.append(("shape", "This answer holds {} lines, and the most one answer keeps is {}. Ask which ones matter most. Nothing was saved.".format(len(v), MOST_LINES), k))
        elif year and k in YEAR_TEXT:
            if not isinstance(v, str):
                bad(k, 'one line of words in quotes: {{"{}": "..."}}'.format(k))
        elif f.get("parts") or k == "mine":
            if not (row(v) or (isinstance(v, list) and all(row(x) for x in v))):
                bad(k, "its named parts ({}), each in words, or a list of such rows".format(", ".join(f.get("parts") or ("words", "talk_to"))))
            elif k == "mine" and [r for r in (v if isinstance(v, list) else [v]) if blank(r.get("words")) != blank(r.get("talk_to"))]:
                fix.append(("shape", 'A decision that is theirs is kept with who they will talk to about it. Ask the person who that is, then save both: {"mine": [{"words": "...", "talk_to": "..."}]}. '
                            "Nothing was saved.", k))
            elif k == "mine":
                fix += mine_fix(v if isinstance(v, list) else [v])
        elif not (isinstance(v, str) or row(v) or (isinstance(v, list) and all(leaf(x) and not isinstance(x, (int, float)) or row(x) for x in v))):
            bad(k, "words in quotes, a list of lines, or named parts in words. A bare number, true or false is not an answer")
    return fix


def page_words(run, new):
    """FIX lines, said when an answer is saved, for words the page cannot print as typed: a phone number, a long dash, an
    exclamation mark, and a promised result in a goal. Whatever the run accepts, the page accepts, so the
    person is asked at once and never after they have said yes. The if-then line is theirs as typed, dash and all."""
    fix = []
    promise = next(rx for label, _, rx in mt.RULES if label == "promise")
    for k, v in new.items():
        if k in STATE or k == "clear_plan":
            continue
        for where, text in mt.strings(v, k):
            if mt.PHONE.search(text):
                fix.append(("hotline", "A page prints no phone number, so this cannot go on it as typed. Ask the person to say it without the number: the number stays with them.", where))
            if k == "if_then":
                continue
            if mt.DASH.search(re.sub(r"(?<=\S) -{2} (?=\S)", " ", text)):  # two hyphens typed between words are the person's own keys, and are printed as typed: no question is spent on them
                fix.append(("dash", "The page is written without long dashes, and this answer has one. Ask the person whether a comma or a period is right in its place, and save it their way.", where))
            if "!" in mt.BOOK_TITLES.sub("", text):
                fix.append(("hype", "The page is written without exclamation marks. Ask the person whether a period is right in its place, and save it their way.", where))
            if k in mt.GOAL_KEYS and any(not mt.forbidden(s, m) for s in mt.sentences(text) for m in promise.finditer(s)):
                fix.append(("promise", "No page prints a promised result, and a goal is the top of the page. Ask the person to say what they will do, in their own words, "
                            "such as the warranty they will offer or the number they will sell.", where))
    return fix


def after_goal(run, ans):
    """FIX when the first step is dated after the goal's own date."""
    act = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}
    goal = ans.get("lead_goal") if not blank(ans.get("lead_goal")) else ans.get("breakthrough")
    step = mt.run_day(run, act.get("by", ""))[0] if not blank(act.get("by")) else None
    due = mt.run_day(run, goal, False)[0] if isinstance(goal, str) and not blank(goal) else None
    if step and due and step > due:
        return [("date", "The first step is for {}, and the goal is to be done by {}. A first step comes before the goal's own date. Ask which of the two days is right.".format(
            mt.plain_date(step, weekday=True), mt.plain_date(due, weekday=True)), "next_action")]
    return []


# ---- the My Year Plan page
def year_plan_page(page, run, everything):
    """FIX lines for a My Year Plan page: the year, the lead goal and the purpose at the top in the person's words, what is
    this tool's own, which lines are theirs, and the money sentence beside the jars."""
    fix, ans = [], run.get("answers") or {}
    if str(run.get("year", "")) not in str(page.get("tool", "")):
        fix.append(("year", "The plan is for {}. Put that year in the page's tool line: My Year Plan {}.".format(run.get("year"), run.get("year")), "tool"))
    goal = ans.get("lead_goal") if not empty(ans.get("lead_goal")) else ans.get("breakthrough")
    when = run_day(run, goal, False)[0] if isinstance(goal, str) and not empty(goal) else None
    plain = set(key(" ".join(plain_date(when, es) for es in (False, True))).split()) | {"by", "para", "el"} if when else set()  # "6/30/27" is shown as June 30, 2027
    if not empty(goal) and not set(key(page.get("headline")).split()) <= set(key(goal).split()) | plain:  # the same rule headline_fix says at the save
        fix.append(("lead", "The headline is the lead goal in the person's own words. Cut words to fit. Never add one.", "headline"))
    if not empty(ans.get("purpose")) and key(ans["purpose"]) not in key(page.get("lede")):
        fix.append(("purpose", "The lede is the purpose sentence, as the person left it.", "lede"))
    if run.get("pass") != "event" and not OURS.search(everything):
        fix.append(("ours", "Say under Where this comes from which parts are this tool's own structure, and that no mentor is credited for them.", "page"))
    if not MY_WORDS.search(everything):
        fix.append(("own-words", 'Say in one plain line which words are the person\'s own: "Everything here is in my own words except the headings and the sources."', "page"))
    if when and key(plain_date(when, page.get("language") == "es", False)) not in key(everything):
        fix.append(("date", "Show the day of the lead goal as a plain date a person can read: {}.".format(plain_date(when, page.get("language") == "es")), "page"))
    for r in rows_in(ans, "mine"):  # a goal that is the person's to decide: their words and who to talk to, in one quiet section, and nowhere else
        words, talk = key(r.get("words")), key(r.get("talk_to"))
        home = [b for b in blocks(page) if MINE_TITLE.search(str(b.get("title", ""))) and words and words in key(" ".join(t for _, t in strings(b)))]
        if not words or not talk or not home or talk not in key(" ".join(t for _, t in strings(home[0]))):
            fix.append(("talk-to", 'Show this under "Mine to decide, in my own time", in the person\'s words, with who to talk to as the run holds it.', str(r.get("words", ""))[:60]))
        rest = {k: v for k, v in page.items() if k not in ("sections", "picture")}
        if words and any(words in key(" ".join(t for _, t in strings(b))) for b in [rest] + [b for b in blocks(page) if b not in home]):
            fix.append(("protected", "This goal is the person's to decide, in their own time. It is shown only under Mine to decide, with who to talk to, and never as the headline, "
                        "a goal in the list, a step or a line of the plan.", str(r.get("words", ""))[:60]))
    j = run.get("jars") if isinstance(run.get("jars"), dict) else None
    said = ans.get("jars_income") if isinstance(ans.get("jars_income"), dict) else {}
    if j and j.get("gross") and j.get("tax_pct") is None and not any(key(t) in key(everything) for t in TAX_ASK):
        fix.append(("tax", "The person did not know their tax share, so nothing was set aside for tax. Say so beside the jars, in these words: " + TAX_ASK[0], "page"))
    if j and TYPICAL.search(str(said.get("amount", ""))) and not TYPICAL_SAID.search(everything):
        fix.append(("typical", "The income changes from month to month, and the figure is a typical month. Say so beside the jars: a typical month.", "page"))
    if not j and any(JAR_TALK.search(t) and re.search(r"\$\s?\d", t) for b in blocks(page) for _, t in strings(b)):
        fix.append(("jars", "The jars were left out of this plan, so no jar amount goes on the page. Take the jars section out.", "page"))
    return fix


# ---- the My Year Plan page file, laid out from the run
PAGE_WORDS = {
    "en": {"tool": "My Year Plan {}", "lede": "My purpose, from Jack Canfield's life purpose exercise{}: ", "draft": " (first draft)", "done_by": "My goal, done by", "start": "I start on",
           "review": "My weekly review", "shift": "My first step, and my if-then line: when and where I will do it", "step": "My first step", "line": "My if-then line", "done": "Done when:",
           "rest": "The rest of my plan, in my words", "stop": "What could stop me", "hours": "My clearest hours, for the hardest task first", "right": "What already went right",
           "bt_sheet": "from Brian Tracy's planning sheet", "bt_frog": "from Brian Tracy's Eat That Frog!", "jc_week": "from Jack Canfield's Weekly Planning Power Hour",
           "jc_past": "from Jack Canfield's Acknowledge Your Positive Past", "mine": "Mine to decide, in my own time", "from": "Where this comes from", "still": "Still to add: ",
           "foot": "Everything here is in my own words except the headings and the sources. Next: {}, I do my first step. Then I say \"check in on my year plan\"{}.", "finish": ", and \"finish my year plan\" when I have half an hour",
           "on": "on {}", "that_day": "on the day of my first step", "no_purpose": "My plan for {}, in my own words.", "total": "Total",
           "way": "What stands in my way", "way_in": "From Brian Tracy's planning sheet.", "learn": "What I will learn", "help": "Whose help I will ask for", "own": "in my words",
           "steps": "Every step, in order", "steps_in": "My top three are in bold, from Brian Tracy's Law of Three: his rule that three of the steps do most of the work.",
           "goals": "My ten goals", "goals_few": "My goals", "goals_in": "From Brian Tracy's ten-goal exercise. The {} I am working on now {} in bold. The first one leads the year.",
           "day": "My day and my week", "off": "My days off", "five": "Five small actions toward my goal", "five_few": "Small actions toward my goal", "five_in": "From Jack Canfield's Rule of Five.", "last": "Last year",
           "last_in": "From Jack Canfield's worksheet and Brian Tracy's two review questions.", "went": "What went right", "differ": "What I would do differently",
           "areas": "What I want in each area", "areas_in": "From Jack Canfield's Vision Exercise.", "area": "Area", "want": "What I want", "jars": "My money jars, each month",
           "jar": "Jar", "share": "Share", "each": "Each month", "percent": "{} percent", "jars_note": "T. Harv Eker's six jars. The percentages are his guideline, shown as his example. ",
           "figure": "From my own figure of ${}{} {} tax.", "typical": " in a typical month", "month": " a month", "before": "before", "after": "after",
           "tax": " My tax jar comes out first: {} percent, ${}. The rest, ${}, is split.",
           "ours": "My own clearest hours, the days off, the {} active goal{} and the if-then line are this tool's own structure, from published research (Gollwitzer and Sheeran, 2006; Dalton and Spiller, 2012; "
                   "Sharif and Shu, 2017; May, Hasher and Healey, 2023). No mentor is credited for them.",
           "count": ("", "one", "two", "three")},
    "es": {"tool": "Mi Plan del A\u00f1o {}", "lede": "Mi prop\u00f3sito, del ejercicio de prop\u00f3sito de vida de Jack Canfield{}: ", "draft": " (primer borrador)", "done_by": "Mi meta, lista para el", "start": "Empiezo el",
           "review": "Mi repaso semanal", "shift": "Mi primer paso, y mi frase si-entonces: cu\u00e1ndo y d\u00f3nde lo voy a hacer", "step": "Mi primer paso", "line": "Mi frase si-entonces", "done": "Listo cuando:",
           "rest": "El resto de mi plan, en mis palabras", "stop": "Lo que me puede frenar", "hours": "Mis mejores horas, para la tarea m\u00e1s dif\u00edcil primero", "right": "Lo que ya sali\u00f3 bien",
           "bt_sheet": "de la hoja de planeaci\u00f3n de Brian Tracy", "bt_frog": "de Eat That Frog! de Brian Tracy", "jc_week": "del Weekly Planning Power Hour de Jack Canfield",
           "jc_past": "de Acknowledge Your Positive Past de Jack Canfield", "mine": MINE_ES, "from": "De d\u00f3nde viene esto", "still": "Falta agregar: ",
           "foot": "Todo aqu\u00ed est\u00e1 en mis palabras, menos los t\u00edtulos y las fuentes. Lo que sigue: {}, doy mi primer paso. Despu\u00e9s digo \"Registra mi d\u00eda en mi plan del a\u00f1o\"{}.", "finish": ", y \"Termina mi plan del a\u00f1o\" cuando tenga media hora",
           "on": "el {}", "that_day": "el d\u00eda de mi primer paso", "no_purpose": "Mi plan para {}, en mis palabras.", "total": "Total",
           "way": "Lo que se interpone", "way_in": "De la hoja de planeaci\u00f3n de Brian Tracy.", "learn": "Lo que voy a aprender", "help": "A qui\u00e9n le voy a pedir ayuda", "own": "en mis palabras",
           "steps": "Todos los pasos, en orden", "steps_in": "Mis tres principales van en negritas, seg\u00fan la Ley de Tres de Brian Tracy: su regla de que tres de los pasos hacen la mayor parte del trabajo.",
           "goals": "Mis diez metas", "goals_few": "Mis metas", "goals_in": "Del ejercicio de diez metas de Brian Tracy. {} en las que trabajo ahora {} en negritas. La primera gu\u00eda el a\u00f1o.",
           "day": "Mi d\u00eda y mi semana", "off": "Mis d\u00edas libres", "five": "Cinco acciones peque\u00f1as hacia mi meta", "five_few": "Acciones peque\u00f1as hacia mi meta", "five_in": "De la Regla de Cinco de Jack Canfield.", "last": "El a\u00f1o pasado",
           "last_in": "De la hoja de trabajo de Jack Canfield y las dos preguntas de repaso de Brian Tracy.", "went": "Lo que sali\u00f3 bien", "differ": "Lo que har\u00eda distinto",
           "areas": "Lo que quiero en cada \u00e1rea", "areas_in": "Del Ejercicio de Visi\u00f3n de Jack Canfield.", "area": "\u00c1rea", "want": "Lo que quiero", "jars": "Mis frascos de dinero, cada mes",
           "jar": "Frasco", "share": "Parte", "each": "Cada mes", "percent": "{} por ciento", "jars_note": "Los seis frascos de T. Harv Eker. Los porcentajes son su gu\u00eda, mostrados como su ejemplo. ",
           "figure": "De mi propia cifra de ${}{} {} de impuestos.", "typical": " en un mes t\u00edpico", "month": " al mes", "before": "antes", "after": "despu\u00e9s",
           "tax": " Mi frasco de impuestos sale primero: {} por ciento, ${}. El resto, ${}, se reparte.",
           "ours": "Mis horas m\u00e1s despejadas, los d\u00edas libres, {} meta{} activa{} y la frase si-entonces son estructura propia de esta herramienta, de investigaci\u00f3n publicada (Gollwitzer y Sheeran, 2006; Dalton y Spiller, 2012; "
                   "Sharif y Shu, 2017; May, Hasher y Healey, 2023). No se le da cr\u00e9dito a ning\u00fan maestro por ellas.",
           "count": ("", "la", "las dos", "las tres")}}
JARS_ES = {"Necessities": "Necesidades", "Financial Freedom Account": "Cuenta de libertad financiera", "Long Term Savings for Spending": "Ahorro a largo plazo para gastar",
           "Education": "Educaci\u00f3n", "Play": "Diversi\u00f3n", "Give": "Dar"}
AREAS_ES = {"financial": "Finanzas", "career and business": "Trabajo y negocio", "free time": "Tiempo libre", "health": "Salud", "health and fitness": "Salud", "relationships": "Relaciones",
            "personal life": "Vida personal", "personal": "Vida personal", "making a difference": "Aportar a otros", "contribution": "Aportar a otros"}
JAR_ROUND = ("Each jar is rounded to a whole dollar, so a jar can be up to one dollar from its exact share, and the jars add up to the amount split.",
             "Cada frasco se redondea a d\u00f3lares enteros, as\u00ed que puede quedar hasta un d\u00f3lar arriba o abajo de su parte exacta, y los frascos suman la cantidad repartida.")
CLOCK = re.compile(r"\b(?:at|a\s+las?|antes\s+de\s+las?|before)\s+\d{1,2}(?::\d{2})?(?:\s*[ap]\.?\s?m\.?)?", I)


def clock_words(text):
    """The clock time said with a day, as a page prints it before the step: "at 8" is written "at 8:00", so the colon that
    follows it is not read as part of the time. A time with minutes or with am or pm stays as typed."""
    m = CLOCK.search(str(text))
    return (m.group(0) + (":00" if re.search(r"\d$", m.group(0)) and ":" not in m.group(0) else "")) if m else ""


def year_page(run):
    """(the page file, notes for the guide) for a My Year Plan run: the fixed parts, the person's answers as they are saved
    and the credit lines, laid out from the run. The guide changes only what needs judgment (a headline cut to length) and
    then runs `page`, which checks every line against the run."""
    ans, es = run.get("answers") or {}, run.get("lang") == "es"
    w, event, notes = PAGE_WORDS["es" if es else "en"], run.get("pass") == "event", []
    has = lambda k: not empty(ans.get(k)) and k not in (run.get("skipped") or [])  # noqa: E731
    text = lambda k: ans.get(k) if isinstance(ans.get(k), str) else ""  # noqa: E731
    items = lambda k: [x for x in ans.get(k) if isinstance(x, str)] if isinstance(ans.get(k), list) else ([text(k)] if text(k) else [])  # noqa: E731
    money = lambda n: "{:,}".format(int(n))  # noqa: E731
    goal = text("lead_goal") or text("breakthrough")
    act = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}
    due, day = mt.run_day(run, goal, False)[0], mt.run_day(run, act.get("by", ""))[0]
    clock = clock_words(act.get("by", ""))
    when = (plain_date(day, es, False, True) if day else str(act.get("by", ""))) + (" " + clock if clock and day else "")
    when = when[:1].upper() + when[1:]
    page = {"tool": w["tool"].format(run.get("year", "")), "business": text("business"), "language": "es" if es else "en", "date": run.get("date", ""), "headline": goal,
            "lede": (w["lede"].format(w["draft"] if event else "") + text("purpose")) if has("purpose") else w["no_purpose"].format(run.get("year", "")), "tone": "calm",
            "figures": [f for f in ({"label": w["done_by"], "value": plain_date(due, es) if due else ""}, {"label": w["start"], "value": (plain_date(day, es, False, True) if day else "")},
                                    {"label": w["review"], "value": re.split(r",| en la | in the | por la | de la ", text("review_slot"))[0].strip()}) if f["value"]],
            "picture": {"block": "shift", "title": w["shift"], "before": w["step"], "after": w["line"],
                        "rows": [{"before": "{}: {}. {} {}".format(when, str(act.get("do", "")).rstrip("."), w["done"], act.get("done_when", "")), "after": run.get("if_then_page") or text("if_then")}]},
            "sections": []}
    for f in page["figures"]:
        f["value"] = f["value"][:1].upper() + f["value"][1:]
    add = page["sections"].append
    quote = lambda k, who, src: {"words": "; ".join(items(k)) if k != "wins" or not event else items(k)[0], "who": w[who], "source": w[src]}  # noqa: E731
    mine = [r for r in rows_in(ans, "mine") if not empty(r.get("words"))]
    mine_block = {"block": "text", "title": w["mine"], "text": "\n\n".join("{}\n\n{} {}".format(r["words"], TALK_TO[es], r.get("talk_to", "")) for r in mine) + "\n\n" + mt.NOT_ADVICE[es]}
    credits = "\n".join("- " + ln for ln in mt.short_credits(run))
    if event:
        add({"block": "voices", "title": w["rest"], "quotes": [quote(k, who, src) for k, who, src in (("obstacle", "stop", "bt_sheet"), ("best_hours", "hours", "bt_frog"), ("review_slot", "review", "jc_week"),
                                                                                                ("wins", "right", "jc_past")) if has(k)]})
        if mine:
            add(mine_block)
        add({"block": "text", "title": w["from"], "text": credits + "\n\n" + w["still"] + ", ".join(run.get("later_page_es" if es else "later_page") or []) + "."})
    else:
        plan = [quote(k, who, "own") for k, who in (("obstacle", "way"), ("skills", "learn"), ("people", "help")) if has(k)]
        if plan:
            add({"block": "voices", "title": w["way"], "intro": w["way_in"], "quotes": plan})
        top, active = {key(x) for x in items("top_steps")}, [key(x) for x in items("active_goals")]
        if has("steps"):
            add({"block": "text", "title": w["steps"], "intro": w["steps_in"], "text": "\n".join("{}. {}".format(n, "**{}**".format(x) if key(x) in top else x) for n, x in enumerate(items("steps"), 1))})
        goals = sorted(items("ten_goals"), key=lambda x: key(x) != key(text("lead_goal")))
        n = min(3, sum(key(x) in active for x in goals))
        if goals:
            plural = (w["count"][n].capitalize(), "van" if n > 1 else "va") if es else (w["count"][n], "are" if n > 1 else "is")
            add({"block": "text", "title": w["goals"] if len(goals) == 10 else w["goals_few"], "intro": w["goals_in"].format(*plural),
                 "text": "\n".join("- " + ("**{}**".format(x) if key(x) in active else x) for x in goals)})
        if mine:
            add(mine_block)
        add({"block": "voices", "title": w["day"], "quotes": [q for q in ([quote("best_hours", "hours", "bt_frog")] if has("best_hours") else []) + ([quote("review_slot", "review", "jc_week")] if has("review_slot") else [])
                                                               + ([quote("rest_days", "off", "own")] if has("rest_days") else [])]})
        if has("five_actions"):
            add({"block": "text", "title": w["five"] if len(items("five_actions")) == 5 else w["five_few"], "intro": w["five_in"], "text": "\n".join("- " + x for x in items("five_actions"))})
        wins, lessons = items("wins"), items("lessons")
        if wins or lessons:
            add({"block": "table", "title": w["last"], "intro": w["last_in"], "columns": [w["went"], w["differ"]],
                 "rows": [[wins[i] if i < len(wins) else "", lessons[i] if i < len(lessons) else ""] for i in range(max(len(wins), len(lessons)))]})
        if isinstance(ans.get("areas"), dict) and ans["areas"]:
            add({"block": "table", "title": w["areas"], "intro": w["areas_in"], "columns": [w["area"], w["want"]], "rows": [[AREAS_ES.get(key(a), a) if es else a, v] for a, v in ans["areas"].items() if isinstance(v, str) and not empty(v)]})
        j = run.get("jars") if isinstance(run.get("jars"), dict) else None
        if j and has("jars_income"):
            said = ans["jars_income"] if isinstance(ans["jars_income"], dict) else {}
            intro = w["figure"].format(money(j["income"]), w["typical"] if mt.TYPICAL.search(str(said.get("amount", ""))) else w["month"], w["before"] if j.get("gross") else w["after"])
            if j.get("gross"):
                intro += w["tax"].format("{:g}".format(j["tax_pct"]), money(j["tax"]), money(j["to_split"])) if j.get("tax_pct") is not None else " " + mt.TAX_ASK[es]
            add({"block": "table", "title": w["jars"], "intro": intro, "columns": [w["jar"], w["share"], w["each"]],
                 "rows": [["{} ({})".format(x["name"], JARS_ES[x["name"]]) if es and x["name"] in JARS_ES else x["name"], w["percent"].format(x["percent"]), "$" + money(x["amount"])] for x in j["jars"]] + [[w["total"], "", "$" + money(j["to_split"])]],
                 "note": w["jars_note"] + JAR_ROUND[es] + " " + (mt.S7_ES if es else mt.S7)})
        ours = w["ours"].format(w["count"][n] or w["count"][1], "s" if n > 1 else "", "s" if n > 1 else "") if es else w["ours"].format(w["count"][n] or "one", "s" if n > 1 else "")
        add({"block": "text", "title": w["from"], "text": credits + "\n\n" + ours})
    page["sections"] = [b for b in page["sections"] if b.get("quotes") or b.get("text") or b.get("rows")]
    page["foot"] = w["foot"].format(w["on"].format(plain_date(day, es, False, True)) if day else w["that_day"], w["finish"] if event else "")
    page["foot"] = page["foot"].replace(": el ", ": El ", 1) if es else page["foot"].replace("Next: on ", "Next: On ", 1)
    return page, notes


if __name__ == "__main__":  # no command of its own: it answers only what version it is
    if sys.argv[1:] == ["version"]:
        print(mt.VERSION)
        print("NEXT: Compare this with the version in SKILL.md; when they differ, set up this tool on this computer again.")
        sys.exit(0)
    sys.exit(mt.usage("mentor_guard.py has no command of its own.", "Use mentor_run.py or mentor_log.py, which are saved beside it."))
