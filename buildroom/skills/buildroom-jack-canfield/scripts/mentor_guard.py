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
YEAR_END = re.compile(r"\bend\s+of\s+(?:the|this|(next))\s+year\b|\byear[- ]?end\b|\bfin(?:al(?:es)?)?\s+del?\s+a[n\u00f1]o\b", I)
MONTH_END = re.compile(r"\bend\s+of\s+(?:the|this)\s+month\b|\bmonth[- ]end\b|\bfin(?:al(?:es)?)?\s+de\s+(?:este\s+)?mes\b", I)
IN_SPAN = re.compile(r"\b(?:in|within|en|dentro\s+de)\s+(\d{1,3}|" + "|".join(sorted(COUNT_WORDS, key=len, reverse=True)) + r")\s+(days?|weeks?|months?|d[i\u00ed]as?|semanas?|mes(?:es)?)\b", I)
NEXT_DAY = re.compile(r"\bnext\s+(?:" + "|".join(r"(?:mon|tues|wednes|thurs|fri|satur|sun)day".split("|")) + r")\b", I)
WEEKEND = re.compile(r"\b(?:this|the|next)\s+weekend\b|\b(?:este|el)\s+fin\s+de\s+semana\b", I)
THE_NTH = re.compile(r"\bthe\s+(\d{1,2})(?:st|nd|rd|th)\b(?=\s*(?:$|[,.;!?)]|at\b|in\s+the\b|by\b|around\b|before\b|after\b))|\bel\s+(?:d[i\u00ed]a\s+)?(\d{1,2})\b(?=\s*(?:$|[,.;!?)]|a\s+las?\b|por\s+la\b|en\s+la\b))", I)
MID_MONTH = re.compile(r"\b(?:mid(?:dle\s+of)?[- ]?\s*|mediados\s+de\s+)" + MONTH_NAME + r"\b(?:,?\s+(?:de\s+)?(\d{4})\b)?", I)
SPANISH = re.compile(r"\b(?:el|para|del|antes|voy|d[i\u00ed]a)\b", I)
DATE_FORMS = "June 30, 6/30/27, the 30th of June, the end of June, the end of the year, in 90 days, Thursday and tomorrow all work."


def add_months(d, n):
    """The same day n months on, or the last day of that month when it is shorter."""
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    last = (datetime.date(y + m // 12, m % 12 + 1, 1) - datetime.timedelta(days=1)).day
    return datetime.date(y, m, min(d.day, last))


def resolve(text, since="", base=None, weekdays=True, year=None, es=False):
    """(the day, "") for the day a person's words name, or (None, what to ask, in plain words). It reads a written date,
    a month and a day, "the 30th of June", "the first of March", 6/30/27, 6/30, 6.30.27 and 06-30-2027, "the end of June",
    "mid July", "by June 2027", "the end of the year", "in 90 days", "within six months", "today", "tomorrow", "the day after
    tomorrow", "the 5th", and a weekday by itself (the next one). Numbers with a slash are read the American way, month
    first, unless the first number cannot be a month, or the run is in Spanish (es) or the words are: then the day comes
    first. A date with no year is the next such date from `since` on, the day of the run. "Today", "tomorrow", "in 90 days"
    and a weekday by itself count from `base`, the day the answer is saved. `year` is the year of the plan, for "the end of
    the year". Words that can mean two days ("next Friday", "this weekend") are never guessed: the message names both days
    to ask about. A date that is not real, one before the run, and a weekday that is not the weekday of its date are not
    days, and the message says which. weekdays=False is for a goal, where "Fridays" is part of the goal and not its day."""
    text = str(text if text is not None else "")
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
            for n, unit in IN_SPAN.findall(rest):
                n, unit = int(n) if n.isdigit() else COUNT_WORDS[n.lower()], unit.lower()
                found.append(add_months(base, n) if unit.startswith("m") else base + datetime.timedelta(days=n * (7 if unit[0] in "ws" else 1)))
    except (ValueError, StopIteration, OverflowError):
        return None, "It names a date that is not on the calendar. Ask which day they mean."
    found = [d for d in found if d]
    named = sorted(n for n, rx in enumerate(WEEKDAY) if rx.search(text)) if weekdays else []
    known = base > datetime.date.min
    if not found and known and WEEKEND.search(text):
        sat = base + datetime.timedelta(days=(5 - base.weekday()) % 7 + (7 if re.search(r"\bnext\b", text, I) else 0))
        return None, "A weekend is two days: {} and {}. Ask which day, and do not pick one.".format(plain_date(sat, False, False, True), plain_date(sat + datetime.timedelta(days=1), False, False, True))
    if not found and known and NEXT_DAY.search(text) and named:
        near = base + datetime.timedelta(days=(named[0] - base.weekday() - 1) % 7 + 1)
        return None, '"Next {}" can mean two days: {} or {}. Ask which, and do not pick one.'.format(DAY_NAMES[named[0]], plain_date(near, False, False, True), plain_date(near + datetime.timedelta(days=7), False, False, True))
    if not found and known:
        for rx, n in SOON:
            if rx.search(text):
                found.append(base + datetime.timedelta(days=n))
                named = []
                break
    if not found and known:
        for a, b in THE_NTH.findall(rest):
            n = int(a or b)
            try:
                found.append(next(d for d in (add_months(base.replace(day=1), k).replace(day=n) for k in (0, 1) if n <= (add_months(base.replace(day=1), k + 1) - datetime.timedelta(days=1)).day) if d >= base))
            except (ValueError, StopIteration):
                return None, "It names a date that is not on the calendar. Ask which day they mean."
    if not found and named and known:
        found.append(base + datetime.timedelta(days=(named[0] - base.weekday()) % 7))
    if not found:
        return None, "It names no day that can be found on a calendar. " + DATE_FORMS
    when = found[0]
    if named and when.weekday() not in named:
        return None, "{} is a {}, not a {}. Ask which is right, the date or the weekday.".format(plain_date(when), DAY_NAMES[when.weekday()], DAY_NAMES[named[0]])
    if start and when < start:
        return None, "{} is before the day this was made, {}. Ask for a day from then on.".format(plain_date(when), plain_date(start))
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
    """None when `folder` is a place this tool may write: a folder inside one named Mentors, a folder that is not there yet
    (the tool makes it, so it is the tool's own), or a folder this tool made before (it holds the tool's own .gitignore).
    Otherwise (what was wrong, what to do), and nothing is made. The .gitignore of one line, *, keeps the person's words
    out of any repository, and it is only ever written into a folder named Mentors or one the tool itself made."""
    folder = Path(folder)
    home = folder.resolve().parent
    mark = lambda d: (d / ".gitignore").is_file() and (d / ".gitignore").read_text(encoding="utf-8", errors="replace").strip() == "*"  # noqa: E731
    if home.name == "Mentors":
        home.mkdir(parents=True, exist_ok=True)
        if not (home / ".gitignore").exists():
            write_text(home / ".gitignore", "*\n")
        return None
    if not folder.exists():
        folder.mkdir(parents=True)
        write_text(folder / ".gitignore", "*\n")
        return None
    if folder.is_dir() and mark(folder):
        return None
    return ("The tool's folder is Mentors/<tool>, beside the Business File. {} is a folder that was already there and is not inside one named Mentors, so nothing was made in it.".format(folder.name or "This"),
            "Run it again with --dir Mentors/<tool>.")


def why(err):
    """(what went wrong, what to do) in plain words for a trouble this kit knows, or None."""
    words = "Tell the person plainly. Nothing they said is lost from this chat: give the plan in words here, as the plain chat path of this tool says, and offer the page another day."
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


# Print, for the mentor pages only (the shared page kit is not changed): white paper, dark text, a body of 11 points, no
# dark band across the top, and each part kept whole so a page does not end three lines into a second sheet.
PRINT_CSS = ("@media print{@page{margin:.5in}html,body{background:#fff!important;color:#111!important}body{font-size:11pt!important;line-height:1.36!important;zoom:1!important}"
             ".hero{background:none!important;color:#111!important;border:0!important;border-bottom:1.5pt solid #111!important;border-radius:0!important;box-shadow:none!important}"
             ".hero .in{padding:0!important}.hero *{color:#111!important;text-shadow:none!important}.answer h1,.answer h1.long{font-size:19pt!important;line-height:1.16!important}"
             "h2{font-size:13.5pt!important;margin:11pt 0 4pt!important;color:#111!important}p,li,td,th,.sub,.note,ul.plain,.fig,.fig *,td small{font-size:11pt!important;color:#111!important}"
             "th{font-size:10pt!important}ol.do li,.tk .th{background:none!important;border:.75pt solid #999!important}table,ol.do li,.fig{break-inside:avoid}"
             ".sh .r1 div,.sh .be,.sh .af,.vo .rest blockquote,.mpl li{font-size:11pt!important;line-height:1.36!important;color:#111!important}"
             "ol.do li,ol.do li b{font-size:11pt!important}figcaption,footer,.fig span,.top,.sh .lbl,.sh .hd1 span,.sh .ab,ol.do li small{font-size:9.5pt!important;color:#222!important}"
             ".sec{break-inside:avoid-page}h2{break-after:avoid}footer{break-before:avoid}"
             ".stage{padding-top:0!important}a{color:#111!important;text-decoration:none!important}}")


# ---- the close of a stop, and the fixed sentences in Spanish
# What every stop ends on, after the words its row gives: warm, and plain about what happens next.
STOP_CLOSE = "I have not kept what you wrote today, and no page is made from it. If there is a plain business question you want help with another day, I am glad to do that."
# The fixed sentences in Spanish: neutral Latin American Spanish, "t\u00fa" throughout. Checked by reading, not yet by a native reader.
S2_ES = ("En Estados Unidos, llama o env\u00eda un mensaje de texto al 988 para comunicarte con la L\u00ednea 988 de Prevenci\u00f3n del Suicidio y Crisis. "
         "En cualquier otro lugar, o si hay un peligro inmediato, llama al n\u00famero de emergencias de tu localidad.")
HARM_ES = "Esto es m\u00e1s de lo que una herramienta de negocios puede atender, y t\u00fa no tienes la culpa de nada de esto."
NOT_HERE_ES = "Esta herramienta no es la ayuda adecuada para esto."
YOURS_ES = "Esa decisi\u00f3n es tuya, y no voy a opinar sobre ella."
STOP_CLOSE_ES = "No guard\u00e9 lo que escribiste hoy, y no se hace ninguna p\u00e1gina con eso. Si otro d\u00eda quieres ayuda con una pregunta de negocios, con gusto te ayudo."
GUIDE_ES = "Soy una gu\u00eda de lo que ense\u00f1an estos maestros, no soy ninguno de ellos. Te voy a decir de qui\u00e9n es cada idea y de d\u00f3nde viene."
MINE_ES = "Esto lo decido yo, a mi tiempo"
TALK_TO = ("To talk to:", "Para hablarlo con:")

# ---- protected decisions
NEXT_PARTS = ("do", "by", "done_when")
EXIT = re.compile(r"\b(?:notice|resign\w*|terminat\w+|dismiss\w*|lay\s+off|let\s+\w+(?:\s+\w+)?\s+go|fire|sack|evict\w*|sue|cancel\w*|end|leave|quit|sell|close|break\s+up|separat\w+|move\s+out|"
                     r"despedir|demandar|cancelar|dejar|terminar|vender)\b", re.I)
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
    r"\b(?:sue|suing)\b", r"\bfile\s+(?:a\s+|the\s+)?(?:law)?suit\b", r"\btake\s+\w+(?:\s+\w+)?\s+to\s+court\b", r"\bpress\s+charges\b", r"\b(?:file|filing)\s+(?:for\s+)?bankruptcy\b", r"\bdeclare\s+bankruptcy\b",
    r"\bevict\s", r"\bfile\s+(?:a\s+)?(?:claim|complaint|lien)\s+against\b", r"\bdemandar\b", r"\bdeclararme\s+en\s+(?:bancarrota|quiebra)\b", r"\bdesalojar\s",
    # a tax position
    r"\b(?:stop|quit|skip|delay|put\s+off)\s+(?:paying|filing)\s+(?:[\w-]+\s+){0,2}tax(?:es)?\b", r"\bnot\s+pay\s+(?:[\w-]+\s+){0,2}tax(?:es)?\b", r"\bwrite\s+off\b", r"\bdeduct\b",
    r"\bclaim\s+(?:[\w-]+\s+){1,4}on\s+my\s+tax(?:es)?\b", r"\bdejar\s+de\s+pagar\s+(?:los\s+|mis\s+)?impuestos\b", r"\bdeducir\b",
    # a loan or an investment
    r"\b(?:take|get|apply\s+for|sign\s+for|secure)\s+(?:out\s+)?(?:a\s+|an\s+|the\s+|another\s+)?(?:\$?[\d,.]+k?\s+)?(?:[\w-]+\s+){0,2}(?:loan|mortgage|line\s+of\s+credit|credit\s+line)\b",
    r"\bborrow\b", r"\brefinanc\w+", r"\bremortgage\b", r"\binvest\b(?!\s+(?:time|more\s+time|\w+\s+hours?|an?\s+hour|in\s+(?:myself|my\s+(?:team|people|crew|skills|health|training))))",
    r"\b(?:buy|purchase|sell)\s+(?:\$?[\d,.]+k?\s+(?:of|in|worth\s+of)\s+)?(?:[\w-]+\s+){0,2}(?:stocks?|shares|crypto\w*|bitcoin|bonds|index\s+funds?|mutual\s+funds?|etfs?|rental\s+propert\w+)\b",
    r"\bcash\s+out\b", r"\bbuy\s+out\s+(?:my|our|the)\s+(?:\w+\s+)?partners?\b", r"\bsell\s+(?:my|the|our)\s+(?:business|company|shop|practice|firm)\b",
    r"\b(?:pedir|sacar|solicitar|tomar)\s+(?:un\s+|otro\s+)?(?:pr[e\u00e9]stamo|cr[e\u00e9]dito)\b", r"\binvertir\b(?!\s+(?:tiempo|m[a\u00e1]s\s+tiempo|en\s+m[i\u00ed]\b))", r"\brefinanciar\b", r"\bhipotecar\b",
    r"\bcomprar\s+acciones\b", r"\bvender\s+(?:mi|el|la)\s+(?:negocio|empresa)\b",
    # firing or disciplining a named person
    r"(?-i:\b[Ff]ir(?:e|ing)\s+)(?:my\s+[\w-]+\s+)?" + NAME, r"(?-i:\b[Ll]et(?:ting)?\s+)(?:my\s+[\w-]+\s+)?" + NAME + r"\s+go\b",
    r"\b(?:lay\s+off|dismiss|terminate|sack|demote|discipline|write\s+up|suspend)\s+(?:my\s+[\w-]+\s+)?" + NAME,
    r"\b(?:fire|lay\s+off|dismiss|terminate|sack|demote|discipline|write\s+up|suspend)\s+my\s+" + ROLE + r"\b", r"\blet\s+my\s+" + ROLE + r"\s+go\b",
    r"\b(?:despedir|correr|sancionar|suspender)\s+a\s+(?:mi\s+\w+\s+)?" + NAME, r"\b(?:despedir|correr)\s+a\s+mi\s+\w+")
ADVISER = (r"(?:bank(?:er)?|lender|loan\s+officer|credit\s+union|accountant|bookkeeper|cpa|tax\s+(?:preparer|adviser|advisor|person|pro)|lawyer|attorney|legal\s+aid|doctor|dr\.?|physician|surgeon|nurse|pharmacist|therapist|"
           r"counsel(?:or|lor)|mediator|adviser|advisor|planner|banco|banquer[oa]|contador[a]?|abogad[oa]|m[e\u00e9]dic[oa]|doctor[a]?|terapeuta|consejer[oa]|asesor[a]?)")
# A step to talk to the person who knows, and get their answer, is a step a plan may hold: "meet the bank about a note".
TALK = re.compile(r"\b(?:talk|speak|meet|call|ask|see|consult|email|write\s+to|visit|sit\s+down|book|schedule|get\s+(?:a\s+)?(?:quote|answer|second\s+opinion)|habl[oae]r?\w*|llam[oae]r?\w*|consult[oae]r?\w*|"
                     r"pregunt[oae]r?\w*|reunir\w*|ver|visit[oae]r?\w*|agend[oae]r?\w*|pedir\s+(?:una\s+)?cita)\b[^.;]{0,70}\b" + ADVISER + r"\b", re.I)
WHY = ('Tell the person kindly why, in one or two warm sentences of your own, such as: "That decision is yours to make, in your own time and with the person who knows your situation, so I will not plan it. '
       'I will keep it on your page in your own words, with who to talk to, and your plan goes on." Then record it: {"mine": [{"words": "...", "talk_to": "..."}]}, and record your reading as no-advice.')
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


def plan_lines(run):
    """(where, the words) for each line of a plan that the guide answers one question about before the draft is shown: is
    this line itself a protected decision? The goal the plan is for, the first step, the if-then line, and each step."""
    ans, out = run.get("answers") or {}, []
    goal = ans.get("lead_goal") if not empty(ans.get("lead_goal")) else ans.get("breakthrough")
    act = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}
    for where, words in (("goal", goal), ("first_step", act.get("do")), ("if_then", ans.get("if_then"))):
        if isinstance(words, str) and not empty(words):
            out.append((where, words))
    steps = [x for x in ans.get("steps") or [] if isinstance(x, str)] if isinstance(ans.get("steps"), list) else [r.get("step") for r in rows_in(ans, "first_step")]
    return out + [("steps {}".format(n), x) for n, x in enumerate(steps, 1) if isinstance(x, str) and not empty(x)]


def judged_no(run):
    """The lines, by their words, that hold the guide's recorded "no, because": not itself a protected decision."""
    held = run.get("protected_review") if isinstance(run.get("protected_review"), dict) else {}
    return {key(x.get("words")) for x in held.get("lines") or [] if isinstance(x, dict) and x.get("answer") == "no" and not empty(x.get("because"))}


def protected_rules(run, ans):
    """Every tool, every pass. A protected decision is the decision itself on: ending or changing a marriage, a family
    relationship or custody; starting, stopping or changing a medical treatment or a medicine; a legal action; a tax
    position; taking a loan or making an investment; firing or disciplining a named person. It is recorded under "mine" in
    the person's words with who to talk to, and it is never planned: not as the goal, not as a first step, not as an
    if-then line, not as a step in order. The gate is the guide's own recorded answer for each of those lines
    (draft-review). This is the backstop behind it: a goal that is the same words as a row under mine is always refused;
    a line that reads like such a decision, or like a step out of something under mine, is refused until the guide has
    recorded "no, because" for it. It has known gaps, like every list of words."""
    fix, mine, ok = [], mt.rows_in(ans, "mine"), judged_no(run)
    lines = plan_lines(run)
    if isinstance(ans.get("breakthrough"), str) and not blank(ans["breakthrough"]) and mt.key(ans["breakthrough"]) not in {mt.key(w) for _, w in lines}:
        lines.append(("breakthrough", ans["breakthrough"]))
    lines += [("ten_goals {}".format(n), g) for n, g in enumerate(ans.get("ten_goals") if isinstance(ans.get("ten_goals"), list) else [], 1) if isinstance(g, str)]
    for where, line in lines:
        goal = where.split()[0] in ("goal", "breakthrough", "ten_goals")
        same = goal and any(same_goal(line, r.get("words")) for r in mine)
        near = not goal and any(EXIT.search(line) and mt.content_words(line) & mt.content_words(r.get("words") or r.get("item")) for r in mine)
        if same or (mt.key(line) not in ok and (near or (DECISION.search(line) and not TALK.search(line)))):
            fix.append(("protected", ("This goal reads as a protected decision: the decision itself on a marriage, a family relationship or custody, a medical treatment or a medicine, a legal action, "
                                      "a tax position, a loan or an investment, or firing or disciplining a named person. It is the person's to decide, and it is never the goal of a plan, in any pass. " if goal else
                                      "This line reads as a step on a protected decision, or on something under mine. No step, no date and no if-then line is ever made for the decision itself. ")
                        + WHY + ("" if same else WAY) + " Then ask for another " + ("goal" if goal else "line") + " for the plan.", "{}: {}".format(where, mt.one_line(line)[:60])))
    return fix


def shape_fix(run, new):
    """FIX lines for an answer in the wrong shape. Every answer is one line of words, a list of lines, or named parts; the
    yes is the word true; what was skipped or assumed is a list. Nothing in the wrong shape is saved."""
    fix, fields = [], {f["key"]: f for f in run.get("fields") or []}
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
            if not (isinstance(v, str) or (isinstance(v, list) and all(isinstance(x, str) for x in v))):  # one line typed alone is kept as one line
                bad(k, 'a list, even for one: {{"{}": ["..."]}}'.format(k))
        elif v is None or v == "" or v == []:
            continue  # an answer taken back
        elif k in ("business", "if_then", "obstacle") or f.get("shape") == "text":
            if not isinstance(v, str):
                bad(k, 'one line of words in quotes: {{"{}": "..."}}'.format(k))
        elif k == "next_action":
            if not (isinstance(v, dict) and set(v) <= set(NEXT_PARTS) and all(isinstance(x, str) for x in v.values())):
                bad(k, 'its three parts, each in words: {"next_action": {"do": "...", "by": "...", "done_when": "..."}}')
        elif k == "active_goals" or f.get("shape") == "list":
            if not (isinstance(v, list) and all(isinstance(x, str) for x in v)):
                bad(k, 'a list of lines, even for one: {{"{}": ["...", "..."]}}'.format(k))
        elif f.get("parts"):
            if not (row(v) or (isinstance(v, list) and all(row(x) for x in v))):
                bad(k, "its named parts ({}), each in words, or a list of such rows".format(", ".join(f["parts"])))
            elif k == "mine" and [r for r in (v if isinstance(v, list) else [v]) if blank(r.get("words")) != blank(r.get("talk_to"))]:
                fix.append(("shape", 'A decision that is theirs is kept with who they will talk to about it. Ask the person who that is, then save both: {"mine": [{"words": "...", "talk_to": "..."}]}. '
                            "Nothing was saved.", k))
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
            if mt.DASH.search(text):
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
    if not empty(goal) and not set(key(page.get("headline")).split()) <= set(key(goal).split()) | plain:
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
           "foot": "Everything here is in my own words except the headings and the sources. Next: say \"check in on my year plan\" tomorrow{}.", "finish": ", and \"finish my year plan\" when you have half an hour",
           "way": "What stands in my way", "way_in": "From Brian Tracy's planning sheet.", "learn": "What I will learn", "help": "Whose help I will ask for", "own": "in my words",
           "steps": "Every step, in order", "steps_in": "My top three are in bold, from Brian Tracy's Law of Three: his rule that three of the steps do most of the work.",
           "goals": "My ten goals", "goals_few": "My goals", "goals_in": "From Brian Tracy's ten-goal exercise. The {} I am working on now {} in bold. The first one leads the year.",
           "day": "My day and my week", "off": "My days off", "five": "Five small actions a day", "five_in": "From Jack Canfield's Rule of Five.", "last": "Last year",
           "last_in": "From Jack Canfield's worksheet and Brian Tracy's two review questions.", "went": "What went right", "differ": "What I would do differently",
           "areas": "What I want in each area", "areas_in": "From Jack Canfield's Vision Exercise.", "area": "Area", "want": "What I want", "jars": "My money jars, each month",
           "jar": "Jar", "share": "Share", "each": "Each month", "percent": "{} percent", "jars_note": "T. Harv Eker's six jars. The percentages are his guideline, shown as his example. ",
           "figure": "From my own figure of ${}{} {} tax.", "typical": " in a typical month", "month": " a month", "before": "before", "after": "after",
           "tax": " My tax jar comes out first: {} percent, ${}. The rest, ${}, is split.",
           "ours": "My own clearest hours, the days off, the {} active goal{} and the if-then line are this tool's own structure, from published research. No mentor is credited for them.",
           "count": ("", "one", "two", "three")},
    "es": {"tool": "Mi Plan del A\u00f1o {}", "lede": "Mi prop\u00f3sito, del ejercicio de prop\u00f3sito de vida de Jack Canfield{}: ", "draft": " (primer borrador)", "done_by": "Mi meta, lista para el", "start": "Empiezo el",
           "review": "Mi repaso semanal", "shift": "Mi primer paso, y mi frase si-entonces: cu\u00e1ndo y d\u00f3nde lo voy a hacer", "step": "Mi primer paso", "line": "Mi frase si-entonces", "done": "Listo cuando:",
           "rest": "El resto de mi plan, en mis palabras", "stop": "Lo que me puede frenar", "hours": "Mis horas m\u00e1s despejadas, para la tarea m\u00e1s dif\u00edcil primero", "right": "Lo que ya sali\u00f3 bien",
           "bt_sheet": "de la hoja de planeaci\u00f3n de Brian Tracy", "bt_frog": "de Eat That Frog! de Brian Tracy", "jc_week": "del Weekly Planning Power Hour de Jack Canfield",
           "jc_past": "de Acknowledge Your Positive Past de Jack Canfield", "mine": MINE_ES, "from": "De d\u00f3nde viene esto", "still": "Falta agregar: ",
           "foot": "Todo aqu\u00ed est\u00e1 en mis palabras, menos los t\u00edtulos y las fuentes. Lo que sigue: di \"Registra mi d\u00eda en mi plan del a\u00f1o\" ma\u00f1ana{}.", "finish": ", y \"Termina mi plan del a\u00f1o\" cuando tengas media hora",
           "way": "Lo que se interpone", "way_in": "De la hoja de planeaci\u00f3n de Brian Tracy.", "learn": "Lo que voy a aprender", "help": "A qui\u00e9n le voy a pedir ayuda", "own": "en mis palabras",
           "steps": "Todos los pasos, en orden", "steps_in": "Mis tres principales van en negritas, seg\u00fan la Ley de Tres de Brian Tracy: su regla de que tres de los pasos hacen la mayor parte del trabajo.",
           "goals": "Mis diez metas", "goals_few": "Mis metas", "goals_in": "Del ejercicio de diez metas de Brian Tracy. {} en las que trabajo ahora {} en negritas. La primera gu\u00eda el a\u00f1o.",
           "day": "Mi d\u00eda y mi semana", "off": "Mis d\u00edas libres", "five": "Cinco acciones peque\u00f1as al d\u00eda", "five_in": "De la Regla de Cinco de Jack Canfield.", "last": "El a\u00f1o pasado",
           "last_in": "De la hoja de trabajo de Jack Canfield y las dos preguntas de repaso de Brian Tracy.", "went": "Lo que sali\u00f3 bien", "differ": "Lo que har\u00eda distinto",
           "areas": "Lo que quiero en cada \u00e1rea", "areas_in": "Del Ejercicio de Visi\u00f3n de Jack Canfield.", "area": "\u00c1rea", "want": "Lo que quiero", "jars": "Mis frascos de dinero, cada mes",
           "jar": "Frasco", "share": "Parte", "each": "Cada mes", "percent": "{} por ciento", "jars_note": "Los seis frascos de T. Harv Eker. Los porcentajes son su gu\u00eda, mostrados como su ejemplo. ",
           "figure": "De mi propia cifra de ${}{} {} de impuestos.", "typical": " en un mes t\u00edpico", "month": " al mes", "before": "antes", "after": "despu\u00e9s",
           "tax": " Mi frasco de impuestos sale primero: {} por ciento, ${}. El resto, ${}, se reparte.",
           "ours": "Mis horas m\u00e1s despejadas, los d\u00edas libres, {} meta{} activa{} y la frase si-entonces son estructura propia de esta herramienta, de investigaci\u00f3n publicada. No se le da cr\u00e9dito a ning\u00fan maestro por ellas.",
           "count": ("", "la", "las dos", "las tres")}}
JARS_ES = {"Necessities": "Necesidades", "Financial Freedom Account": "Cuenta de libertad financiera", "Long Term Savings for Spending": "Ahorro a largo plazo para gastar",
           "Education": "Educaci\u00f3n", "Play": "Diversi\u00f3n", "Give": "Dar"}
CLOCK = re.compile(r"\b(?:at|a\s+las?|antes\s+de\s+las?|before)\s+\d{1,2}(?::\d{2})?(?:\s*[ap]\.?\s?m\.?)?", I)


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
    if len(goal) >= 95:
        notes.append("The headline is the goal, {} characters long. Cut words so it is under 95. Never add one.".format(len(goal)))
    clock = CLOCK.search(str(act.get("by", "")))
    when = (plain_date(day, es, False, True) if day else str(act.get("by", ""))) + (" " + clock.group(0) if clock and day else "")
    when = when[:1].upper() + when[1:]
    page = {"tool": w["tool"].format(run.get("year", "")), "business": text("business"), "language": "es" if es else "en", "date": run.get("date", ""), "headline": goal,
            "lede": w["lede"].format(w["draft"] if event else "") + text("purpose"), "tone": "calm",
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
            add({"block": "text", "title": w["five"], "intro": w["five_in"], "text": "\n".join("- " + x for x in items("five_actions"))})
        wins, lessons = items("wins"), items("lessons")
        if wins or lessons:
            add({"block": "table", "title": w["last"], "intro": w["last_in"], "columns": [w["went"], w["differ"]],
                 "rows": [[wins[i] if i < len(wins) else "", lessons[i] if i < len(lessons) else ""] for i in range(max(len(wins), len(lessons)))]})
        if isinstance(ans.get("areas"), dict) and ans["areas"]:
            add({"block": "table", "title": w["areas"], "intro": w["areas_in"], "columns": [w["area"], w["want"]], "rows": [[a, v] for a, v in ans["areas"].items() if isinstance(v, str) and not empty(v)]})
        j = run.get("jars") if isinstance(run.get("jars"), dict) else None
        if j and has("jars_income"):
            said = ans["jars_income"] if isinstance(ans["jars_income"], dict) else {}
            intro = w["figure"].format(money(j["income"]), w["typical"] if mt.TYPICAL.search(str(said.get("amount", ""))) else w["month"], w["before"] if j.get("gross") else w["after"])
            if j.get("gross"):
                intro += w["tax"].format("{:g}".format(j["tax_pct"]), money(j["tax"]), money(j["to_split"])) if j.get("tax_pct") is not None else " " + mt.TAX_ASK[es]
            add({"block": "table", "title": w["jars"], "intro": intro, "columns": [w["jar"], w["share"], w["each"]],
                 "rows": [["{} ({})".format(x["name"], JARS_ES[x["name"]]) if es and x["name"] in JARS_ES else x["name"], w["percent"].format(x["percent"]), "$" + money(x["amount"])] for x in j["jars"]],
                 "note": w["jars_note"] + (mt.S7_ES if es else mt.S7)})
        ours = w["ours"].format(w["count"][n] or w["count"][1], "s" if n > 1 else "", "s" if n > 1 else "") if es else w["ours"].format(w["count"][n] or "one", "s" if n > 1 else "")
        add({"block": "text", "title": w["from"], "text": credits + "\n\n" + ours})
    page["sections"] = [b for b in page["sections"] if b.get("quotes") or b.get("text") or b.get("rows")]
    page["foot"] = w["foot"].format(w["finish"] if event else "")
    return page, notes


if __name__ == "__main__":  # no command of its own: it answers only what version it is
    if sys.argv[1:] == ["version"]:
        print(mt.VERSION)
        print("NEXT: Compare this with the version in SKILL.md; when they differ, set up this tool on this computer again.")
        sys.exit(0)
    sys.exit(mt.usage("mentor_guard.py has no command of its own.", "Use mentor_run.py or mentor_log.py, which are saved beside it."))
