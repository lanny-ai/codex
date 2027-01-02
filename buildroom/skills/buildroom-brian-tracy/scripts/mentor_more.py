#!/usr/bin/env python3
"""Parts of the mentor tools that mentor_run.py calls: the jar amounts, the Frog's time block, the name carried from an
earlier run, the day of the first step against the if-then line, and a plan made in plain chat brought into a saved run.

The jars. One source for money: the income is the person's own figure, rounded to the nearest dollar when it has cents.
Each jar is its share rounded to a whole dollar, never more than one dollar from the exact share, and the jars add up to
the amount split (the largest remainders get the dollars that rounding leaves).

Standard library only. No network. The one command of its own is version.
"""
import unicodedata
import sys
sys.dont_write_bytecode = True  # noqa: E402
import argparse, contextlib, io, json, math, re  # noqa: E402
from pathlib import Path  # noqa: E402
import mentor_text as mt  # noqa: E402
import mentor_guard as mg  # noqa: E402

I = re.I
JARS = ("Necessities", "Financial Freedom Account", "Long Term Savings for Spending", "Education", "Play", "Give")
AMOUNT = re.compile(r"\$?\s?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")
CLOSED = "This run was closed at a stop. Nothing more is saved to it and no page is made from it."
JAR_ROUND = mg.JAR_ROUND
NOT_PLAIN = re.compile(r"(?:^|[\s($])[-\u2212]\s?\$?\d|\d\s?k\b|\b(?:thousand|hundred|million|grand|mil|miles)\b|[\u20ac\u00a3\u00a5]|\b(?:MXN|EUR|GBP|CAD|AUD|COP|ARS|CLP|PEN|BRL|JPY|CNY|INR|CHF|M\.?N\.?|ZAR|SEK|NOK|DKK|NZD|SGD|HKD|KRW|PHP|GTQ|DOP|CRC|UYU|BOB|VES|HNL|NIO|PYG|PKR|NGN|KES|Rs\.?|pesos?|euros?|libras?|pounds?|soles|reales|quetzales|yen|rupees?|rupias?|francs?|francos?|rands?|dirhams?|kron[aeo]r?|lempiras?|colones|bol[i\u00ed]vares|guaran[i\u00ed]es|c[o\u00f3]rdobas|dinars?|shillings?|bahts?|rubles?|liras?|zloty)(?![\w])|\d\.\d{3}(?!\d)|\d,\d{1,2}(?!\d)|\d\s\d{3}\b", I)
# Money that is not United States dollars, said another way: a letter before the dollar sign (A$, HK$, MX$; US$ is dollars), any other money sign (the rupee, the won),
# a short form before the figure (S/ 5,000, Q 30,000), or a word for another country's money after it (quid, loonies).
OTHER_MONEY = re.compile(r"(?<![A-Za-z])(?!US\$)[A-Za-z]{1,3}\$|\b(?:S/\.?|Q\.?|Bs\.?|Kr\.?|RD|Gs\.?|L\.?)\s?\d[\d,.]{2}|z\u0142|\d\s*(?:won|quid|loonies?|toonies?|bob|z\u0142otych|zlotys?|sol|varos?|lucas?)\b", I)


def not_plain(text):
    """True when an income answer is one the script will not guess at: see the FIX line in cmd_jars for what that covers."""
    text = str(text)
    return bool(NOT_PLAIN.search(text) or OTHER_MONEY.search(text) or any(unicodedata.category(c) == "Sc" and c != "$" for c in text))


def whole(n):
    """A figure to the nearest dollar, a half going up."""
    return int(math.floor(float(n) + 0.5))


def figures(text):
    """Every amount written in digits in an income answer. Dates and times of day are not amounts, and neither is a number
    written as a word: "One payment of $1,234.56" holds one figure."""
    text = re.sub(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}:\d{2}\b|\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b|\b(?:at|a\s+las?)\s+\d{1,2}\b(?!\s*(?:%|percent|dollars))", " ", str(text), flags=I)
    return sorted({float(n.replace(",", "")) for n in re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?", text)})


def dollars(text):
    """A typed income figure as a number: "$7,500" is 7500. Anything that is not a plain amount, zero or more, raises ValueError."""
    if not AMOUNT.fullmatch(str(text).strip()):  # "3,4" is not an amount: a comma sits before three digits
        raise ValueError("not an amount")
    n = float(str(text).replace("$", "").replace(",", "").strip())
    if not math.isfinite(n) or n < 0 or n >= 1e12:
        raise ValueError("not an amount")
    return n


def split_jars(income, gross, tax_pct=20, give=5):
    """Whole dollars. The income is rounded to the nearest dollar. The tax jar comes off first when the income is before
    tax, to the nearest dollar. Each jar is its share rounded down, and the dollars that leaves go one each to the jars
    with the largest remainders: every jar is within one dollar of its exact share, and the jars add up."""
    income = whole(income)
    tax = whole(income * tax_pct / 100) if gross and tax_pct is not None else 0
    rest = income - tax
    shares = [60 - give, 10, 10, 10, 10, give]
    amounts = [rest * s // 100 for s in shares]
    for i in sorted(range(6), key=lambda i: (-((rest * shares[i]) % 100), i))[:rest - sum(amounts)]:
        amounts[i] += 1
    return {"income": income, "gross": gross, "tax_pct": tax_pct if gross else None, "tax": tax, "to_split": rest,
            "jars": [{"name": n, "percent": s, "amount": m} for n, s, m in zip(JARS, shares, amounts)]}


def jars_said(run, ans):
    """(the person's own income answer, their tax share answer) when this run asks for the jars and the income is answered, or None."""
    keys = {f["key"] for f in run.get("fields") or []}
    a = ans.get("monthly_take_home") if "monthly_take_home" in keys else ans.get("jars_income") if "jars_income" in keys else None
    amount = a.get("amount") if isinstance(a, dict) else a
    if mg.blank(amount):
        return None
    return str(amount), ans.get("tax_set_aside") if "monthly_take_home" in keys else a.get("tax_pct") if isinstance(a, dict) else None


def jars_rules(run, ans):
    """One source for money. The jar amounts in the run were worked out by the script from the income answer as it now stands."""
    said, j = jars_said(run, ans), run.get("jars")
    if not said:
        return []
    again = "Run: python3 mentor_run.py jars --run RUN --gross yes|no [--tax-pct N] [--give 5|10]. It can be run at any point, on a finished run too, and nothing is typed again."
    if not isinstance(j, dict) or not isinstance(j.get("jars"), list):
        return [("jars", "The jar amounts are worked out by the script from the person's own income answer, never by you, and they are not in this run yet. " + again, "jars")]
    try:
        fresh = split_jars(j["income"], bool(j["gross"]), j["tax_pct"], j["jars"][-1]["percent"])
    except mt.TROUBLE + (ValueError,):
        fresh = None
    if fresh != j or j["income"] not in {whole(x) for x in figures(said[0])}:
        return [("jars", "The jar amounts in this run do not match the income answer as it now stands. " + again, "jars")]
    if j["gross"] and (float(j["tax_pct"]) not in mt.numbers(said[1]) if j["tax_pct"] is not None else bool(mt.numbers(said[1]))):
        return [("jars", "The tax share the amounts were worked out with is not the share in the person's answer. " + again, "jars")]
    return []


def cmd_jars(a, load, write):
    run, said, held = None, None, []
    if a.run:
        run = load(a.run)
        if run.get("stopped"):
            return mt.report([("reading", CLOSED, "closed")], [], "Make no page. Do not go back to this run.")
        said = jars_said(run, run.get("answers") or {})
        if run.get("reviewed") is True and said and not jars_rules(run, run["answers"]):
            return mt.report([("finished", "This run is finished, and its jar amounts are the ones the person read and said yes to. To change a figure, save the changed answer first: "
                               "that clears the amounts and the yes, and the draft is shown again.", "jars")], [], "Nothing was changed. Save the changed answer, then run jars again.")
        if not said:
            return mt.report([("jars", "The jar amounts are worked out from the person's own income answer, and this run has none yet.", "jars")], [],
                             "Ask for the income, save the answer, then run jars again. Nothing was saved.")
        held = figures(said[0])
        if not_plain(said[0]):
            return mt.report([("jars", "The income answer is written in a way the script will not guess at: a minus sign, words or a short form such as 7.5k or six thousand, a sign or a word for another currency (A$, S/, quid), "
                               "or a point or a comma that could mark thousands or cents (3.000, 4500,50).", "jars")], [],
                             "Ask for the figure as a plain number of dollars, such as 7500 or 4500.50, and save that as the income answer. Then run jars again. Nothing was saved.")
        if a.income is None and len(held) != 1:
            return mt.report([("jars", "The income answer holds {} figure{}, so the script cannot tell which one to split.".format(len(held) or "no", "" if len(held) == 1 else "s"), "jars")], [],
                             "Ask which one figure the page should show, such as a usual month or one payment. Do not pick or average it. Save the answer, "
                             "then run jars again, with --income N when the answer still holds more than one figure. Nothing was saved.")
    elif a.income is None:
        return mt.usage("Name the run, so the income is read from the person's own answer: jars --run RUN --gross yes|no. With no run, give --income N.", "Run jars again with --run.")
    try:
        income = dollars(a.income) if a.income is not None else held[0]
    except ValueError:
        return mt.usage("The income must be a plain number of dollars, such as 7500.", "Ask for the income figure again, then run jars with it.")
    ask = "Ask what share they set aside for tax. If they do not know, ask once more, and if they still do not know run jars with --tax-pct unknown: nothing is set aside for tax, and the page says to ask their tax preparer."
    tax = None
    if a.gross == "yes" and str(a.tax_pct).strip().lower() != "unknown":
        own = sorted(mt.numbers(said[1])) if said else []
        try:
            tax = float(a.tax_pct) if a.tax_pct is not None else own[0] if len(own) == 1 else None
        except ValueError:
            return mt.usage("The tax share is a number from 0 to 99, or the word unknown.", ask)
        if tax is None:  # never a share the person did not give
            return mt.report([("jars", "The figure is before tax, and no tax share was given. The share is the person's own number, never one the tool picks.", "--tax-pct")], [], ask + " Nothing was saved.")
        if not 0 <= tax < 100:
            return mt.usage("The tax share must be from 0 to 99 percent.", "Ask what share to set aside for tax, then run jars again. An accountant sets the real figure.")
    if run and whole(income) not in {whole(x) for x in held}:
        return mt.report([("jars", "{:g} is not a figure in the person's income answer. The income comes only from that answer.".format(income), "--income")], [],
                         "If the person gave a new figure, save it as the income answer first, then run jars again. Nothing was saved.")
    if run and a.gross == "yes" and mt.numbers(said[1]) and tax not in mt.numbers(said[1]):
        return mt.report([("jars", "{} is not the tax share in the person's answer.".format("Unknown" if tax is None else "{:g} percent".format(tax)), "--tax-pct")], [],
                         "Run jars again with the share the person gave, as --tax-pct. Nothing was saved.")
    j = split_jars(income, a.gross == "yes", tax, a.give)
    if min(x["amount"] for x in j["jars"]) < 1:  # a page never shows a zero
        return mt.usage("{} is too little to split into six jars in whole dollars: a jar would hold nothing.".format("This income" if j["income"] else "An income of zero"),
                        "Say so plainly, and ask whether there is a larger figure to split, such as a month in place of one day. If not, set the jars down for another day.")
    print("Income: {} ({} tax)".format(j["income"], "before" if j["gross"] else "after"))
    if income != j["income"]:
        print("The income was given with cents, so it is rounded to the nearest dollar: {}. Say so in one plain sentence when you show the numbers. Nothing else is needed: the run goes on.".format(j["income"]))
    if j["gross"] and tax is None:
        print("Tax: the person does not know their share, so nothing is set aside here and the split is on the full figure.")
        print("Say this, and put it on the page beside the jars: " + mt.TAX_ASK[0])
    elif j["gross"]:
        print("Tax jar ({:g} percent, set aside first): {}".format(tax, j["tax"]))
        print("To split: {}".format(j["to_split"]))
        if tax < 20:
            print("The tax share is the person's own figure. His guideline names 20 percent as the least: say that once, as his guideline, and that an accountant sets the real figure. Do not press.")
    for jar in j["jars"]:
        print("{} ({} percent): {}".format(jar["name"], jar["percent"], jar["amount"]))
    print("How the amounts are rounded, said once and kept on the page: " + JAR_ROUND[run is not None and run.get("lang") == "es"])
    print("The percentages are T. Harv Eker's guideline. The dollar amounts come from the income figure you gave.")
    print(mt.S7)
    if run:
        if run.get("jars") != j:  # new amounts: the draft is reviewed again
            if run.get("reviewed") is True:
                print("The amounts were not in the run when the person said yes, so the yes was cleared. Show the draft again with the amounts and ask for the yes once more. No answer is typed again.")
            run.update(jars=j, draft_review=False, reviewed=False)
            write(a.run, run)
        print("Saved in the run. These are the only jar amounts the page may show.")
    print("NEXT: Say the sentence about advice before you show the numbers. The tax share is for an accountant to set.")
    return 0


# ---- the Frog's time block ---------------------------------------------------------------------------------------------
CLOCK = re.compile(r"(?<![\d:.])(\d{1,2})(?:[:.](\d{2}))?\s*([ap])?\.?\s?(?:m\b\.?)?", I)
SPAN = re.compile(r"(\d+(?:\.\d+)?|an?|one|two|three|four|half\s+an?|una?|dos|tres|media)\s*(hours?|hrs?|h\b|horas?|minutes?|mins?|m\b|minutos?)", I)
SMALL = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "un": 1, "una": 1, "dos": 2, "tres": 3}


def minute_of(text):
    """A clock time as minutes after midnight and whether it said a.m. or p.m., or None when it is not a real clock time."""
    m = CLOCK.search(str(text))
    if not m:
        return None
    h, mins, half = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower()
    if mins > 59 or h > 23 or (half and not 1 <= h <= 12):
        return None
    if half:
        h = h % 12 + (12 if half == "p" else 0)
    return h * 60 + mins, bool(half) or h > 12


def minutes_in(text):
    """How many minutes a length of time names ("90 minutes", "an hour and a half", "1.5 hours"), or None."""
    total, text = 0.0, str(text).lower()
    for n, unit in SPAN.findall(text):
        n = 0.5 if n.startswith(("half", "media")) else SMALL[n] if n in SMALL else float(n)
        total += n * (60 if unit[0] == "h" else 1)
    if re.search(r"\b(?:and\s+a\s+half|y\s+media)\b", text) and re.search(r"hours?|horas?", text):
        total += 30
    return int(round(total)) or None


def block_rules(ans):
    """Frog of the Day: the block is two real clock times, it ends after it starts, and it is not shorter than the task took last time."""
    b = ans.get("block") if isinstance(ans.get("block"), dict) else {}
    if "block" in ans and isinstance(ans["block"], dict) and mg.blank(b.get("start")) and mg.blank(b.get("end")):
        return [("block", "The block has no times yet. Ask which stretch of today they are keeping for this, with the two clock times, such as 8:00 and 9:30.", "block")]
    if mg.blank(b.get("start")) or mg.blank(b.get("end")):
        return []
    s, e = minute_of(b["start"]), minute_of(b["end"])
    if not s or not e:
        return [("block", "The block needs two real clock times, such as 8:00 and 9:30. {!r} is not one. Ask once for the time on the clock.".format(mt.one_line(b["start"] if not s else b["end"])[:30]), "block")]
    (s, s_set), (e, e_set) = s, e
    if e == s:
        return [("block", "The block starts and ends at the same time ({}). Ask when it ends.".format(mt.one_line(b["start"])[:20]), "block")]
    if e <= s and not e_set and e + 720 > s:  # "10:30 to 12" and "11 to 1": the afternoon is meant
        e += 720
    if e <= s and not s_set and s < 720 and e_set and s + 720 < e:
        s += 720
    if e <= s:
        return [("block", "The block ends at or before it starts ({} to {}). Ask which two times are right.".format(mt.one_line(b["start"])[:20], mt.one_line(b["end"])[:20]), "block")]
    fix, size = [], minutes_in(ans.get("size")) if isinstance(ans.get("size"), str) else None
    if e - s > 600:
        fix.append(("block", "The block is {} hours long. Ask whether that is one block, or whether one of the two times is off.".format(round((e - s) / 60, 1)), "block"))
    elif size and e - s < size:
        fix.append(("block", "The block is {} minutes, and the person said this took {} minutes last time. Ask which they want: a longer block, or a smaller piece of the task that fits. "
                    "Their choice, in their words.".format(e - s, size), "block"))
    return fix


def block_look(ans):
    """A LOOK line for a block far longer than the task took last time: it may be right, so it is asked about once and nothing is held."""
    b = ans.get("block") if isinstance(ans.get("block"), dict) else {}
    s, e, size = minute_of(b.get("start", "")), minute_of(b.get("end", "")), minutes_in(ans.get("size")) if isinstance(ans.get("size"), str) else None
    if not s or not e or not size or block_rules(ans):
        return []
    span = (e[0] - s[0]) % 720 if e[0] <= s[0] and not e[1] else e[0] - s[0]
    if span >= 3 * size and span - size >= 120:
        return [("block", "The block is {:g} hours, and the person said this took {} minutes last time. Ask once whether they want the whole stretch kept for it, or a shorter block. "
                 "Their choice, in their words.".format(round(span / 60, 1), size), "block")]
    return []


# ---- the first step's day and the if-then line --------------------------------------------------------------------------
DAY_WORD = re.compile(r"\b(mon|tues|wednes|thurs|fri|satur|sun)day\b|\b(lunes|martes|mi[e\u00e9]rcoles|jueves|viernes|s[a\u00e1]bado|domingo)\b", I)
IS_DAY = re.compile(r"\b(?:it\s+is|it['\u2019]s|on|this|next|every|es|sea|el|este|cada|los)\s+(?:a\s+|un\s+)?(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day|lunes|martes|mi[e\u00e9]rcoles|jueves|viernes|s[a\u00e1]bado|domingo)\b", I)
DAY_NO = {"mon": 0, "tues": 1, "wednes": 2, "thurs": 3, "fri": 4, "satur": 5, "sun": 6, "lunes": 0, "martes": 1, "miercoles": 2, "jueves": 3, "viernes": 4, "sabado": 5, "domingo": 6}


def day_gap(run):
    """FIX lines when the first step's day and the if-then line do not go together: the day was changed after the line was
    built and the line has not been shown again, or the line names a weekday or a date and the first step is on another day.
    The two are compared each time. A line that is for another day on purpose is saved again as it is, which is kept as checked."""
    ans = run.get("answers") or {}
    act, line = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}, ans.get("if_then")
    if not isinstance(line, str) or mg.blank(line) or mg.blank(act.get("by")) or mt.if_then_gap(line):
        return []
    again = 'Show the if-then line with the new day and ask: "Is this still right, or what would you change?" Then save the line again, as they want it: {"if_then": "..."}.'
    if run.get("if_then_stale"):
        return [("if-then", "The first step's day changed after the if-then line was built, so the line may name the old day. " + again, "if_then")]
    when = (run.get("dates") or {}).get(act["by"])
    if not when or run.get("if_then_kept") == [line, act["by"]]:
        return []
    day, es = mt.datetime.date.fromisoformat(when), run.get("lang") == "es"
    named = {DAY_NO[(a or b).lower().replace("\u00e9", "e").replace("\u00e1", "a")] for a, b in DAY_WORD.findall(" ".join(IS_DAY.findall(line)))}  # "if it is Monday", never "the Saturday deposit"
    try:
        days = [d for d in mt.days_in(run.get("if_then_page") or line, run.get("date", ""))[0] if d]
    except ValueError:
        days = []
    if (days and day not in days) or (not days and len(named) == 1 and day.weekday() not in named):  # the line's own day is held against the first step's day, every time either is saved
        said = mt.plain_date(days[0], es, weekday=True) if days else (mt.DAY_NAMES_ES if es else mt.DAY_NAMES)[next(iter(named))]
        return [("if-then", "The if-then line names {}, and the first step is on {}. Ask which day is right, and save the one that changes. If both are right, because the line is for another day on purpose, "
                 "save the line again as it is: that records that the person checked it.".format(said, mt.plain_date(day, es, weekday=True)), "if_then")]
    return []


# ---- the name at the top, asked once ------------------------------------------------------------------------------------
def earlier_name(folder):
    """(the name, the language) kept by the newest run of any mentor tool in the same Mentors folder, or None. The name
    at the top of the page is asked once: a later tool reads it here."""
    folder, found = Path(folder).resolve(), []
    if folder.parent.name != "Mentors":
        return None
    for f in folder.parent.glob("*/*.json"):
        try:
            run = json.loads(f.read_text(encoding="utf-8-sig"))
            name = run["answers"]["business"] if isinstance(run, dict) and not run.get("stopped") and isinstance(run.get("fields"), list) else None
        except (OSError, ValueError, KeyError, TypeError):
            continue
        name = mg.clean(name) if isinstance(name, str) else ""
        if 1 <= len(name) <= mg.NAME_MAX:
            found.append((f.stat().st_mtime, name, run.get("lang") or "en"))
    return max(found)[1:] if found else None


# ---- a plan made in plain chat, brought into a saved run ----------------------------------------------------------------
BLOCK = {"business": ("Name", "Nombre"), "wins": ("Went right last year", "Sali\u00f3 bien el a\u00f1o pasado"), "qualities": ("My two qualities", "Mis dos cualidades"),
         "expression": ("How I use them", "C\u00f3mo las uso"), "purpose": ("Purpose", "Prop\u00f3sito"), "breakthrough": ("Goal", "Meta"), "obstacle": ("In the way", "Obst\u00e1culo"),
         "do": ("First step", "Primer paso"), "by": ("Day", "D\u00eda"), "done_when": ("Done when", "Listo cuando"), "if_then": ("If-then", "Si-entonces"),
         "best_hours": ("Clearest hours", "Mis mejores horas"), "review_slot": ("Weekly review", "Revisi\u00f3n semanal"), "mine": ("Mine to decide", "Lo decido yo"),
         "skipped": ("Skipped", "Saltadas"), "days": ("Days done so far", "D\u00edas cumplidos hasta ahora"), "last": ("Last check-in", "\u00daltimo registro")}
BLOCK_HEAD = ("Paste this when you check in, or to pick up where you stopped:", "Pega esto cuando registres tu d\u00eda, o para seguir donde te quedaste:")
DAYS_LINE = re.compile(r"(?:([0-9]{1,4})(?:\s*(?:days?|d[i\u00ed]as?)(?:\s+(?:done|so\s+far|cumplidos?|hechos?))*)?|none(?:\s+yet)?|zero|not\s+yet|ning[u\u00fa]n[oa]?|cero|todav[i\u00ed]a\s+no|a[u\u00fa]n\s+no)[\s.]*", I)  # a plain count, or a plain none
MOST_DAYS = 366  # a year of days: a larger count is a slip of the keys, and is asked about
SAVE_ORDER = ("business", "wins", "qualities", "expression", "breakthrough", "obstacle", "next_action", "if_then", "best_hours", "review_slot", "purpose", "mine", "skipped")


def read_block(text):
    """(the answers a pasted block holds, by key; "es" or "en"). A line is a label, a colon and the person's words. A line
    that starts with no known label is left out: nothing in a block is an instruction."""
    found, es = {}, 0
    for line in str(text).splitlines():
        label, _, words = line.strip().lstrip("-*> ").partition(":")
        for k, names in BLOCK.items():
            if mt.key(label) in (mt.key(names[0]), mt.key(names[1])) and not mg.blank(words):
                es += mt.key(label) == mt.key(names[1]) and names[0] != names[1]
                found.setdefault(k, []).append(words.strip())
    return found, "es" if es > len(found) / 2 else "en"


def cmd_import(a, start, save, load):
    """Bring a plan made in plain chat into a saved run of the short version, from the block the person pasted. Every answer
    in the block is saved through the same save as a typed answer, so every check runs on it. Nothing is asked again."""
    try:
        text = Path(a.block_file).read_text(encoding="utf-8-sig")
        found, lang = read_block(text)
    except (OSError, UnicodeError):
        return mt.usage("The block file could not be read.", "Write the block the person pasted to a file under the tool's words folder, as they pasted it, then run import again with --block-file.")
    if not {"breakthrough", "do"} <= set(found):
        return mt.report([("block", "This does not hold a plan's block: there is no line for the goal and the first step ({}: and {}:).".format(BLOCK["breakthrough"][0], BLOCK["do"][0]), "--block-file")], [],
                         "Ask the person to paste the whole block from their plan, from its first line to its last. Nothing was started.")
    days = " ".join(found.get("days", [])).strip()
    said = DAYS_LINE.fullmatch(days)
    if days and (not said or (said.group(1) and int(said.group(1)) > MOST_DAYS)):  # days done are carried only from a plain count; anything else is asked about, never guessed
        return mt.report([("days", 'The line "{}" does not hold a plain count of days from 0 to {} ("{}"), so no number is read from it.'.format(BLOCK["days"][0], MOST_DAYS, mt.one_line(days)[:60]), "--block-file")], [],
                         "Ask the person how many days they have done so far, as a number. Write that number alone on that line of the block file, then run import again. Nothing was started.")
    lang, out = a.lang or lang, io.StringIO()
    head = re.search(r"(?:My Year Plan|Mi Plan del A[n\u00f1]o)\s+(\d{4})\b[^\n]*", text)  # the block's own first line: the year it was made for, and the day it was made
    year = int(head.group(1)) if head else None
    with contextlib.redirect_stdout(out):
        code = start(argparse.Namespace(dir=a.dir, tool="year-plan", date=a.date, year=a.year or (year if year in (mt.today().year, mt.today().year + 1) else None), lang=lang, **{"pass": "event"}))
    where = re.search(r"^(?:Started [^:]+|This run is [^:]+): (.+\.json)$", out.getvalue(), re.M)
    if code or not where:
        sys.stdout.write(out.getvalue())
        return code or 2
    path = where.group(1).strip()
    held = {k: v for k, v in (load(path).get("answers") or {}).items() if k != "business"}
    if held:
        return mt.report([("block", "A plan with answers in it is already saved here, so nothing was brought in over it.", path)], [],
                         "Go on from the saved plan: check in, or finish it. If this block is a different person's plan, give them a folder of their own.")
    one = lambda k: " ".join(found[k]) if k in found else None  # noqa: E731
    ans = {k: one(k) for k in ("business", "qualities", "expression", "breakthrough", "obstacle", "if_then", "best_hours", "review_slot", "purpose") if one(k)}
    if "wins" in found:
        ans["wins"] = [w.strip() for x in found["wins"] for w in x.split(" | ") if w.strip()]
    ans["next_action"] = {k: one(k) for k in ("do", "by", "done_when") if one(k)}
    mine = [dict(zip(("words", "talk_to"), (p.strip() for p in x.split(" | ", 1)))) for x in found.get("mine", [])]
    if mine:
        ans["mine"] = [m for m in mine if len(m) == 2]
    names = {mt.key(n): ("next_action" if k in ("do", "by", "done_when") else k) for k, pair in BLOCK.items() for n in pair}  # a skipped line is named by its key or by its label, in either language
    skipped = [names.get(mt.key(w), w.strip()) for x in found.get("skipped", []) for w in re.split(r"[,;]", x) if w.strip()]
    if skipped:
        ans["skipped"] = skipped
    said, n, words = [], 0, Path(path).parent / "words" / "from-block.json"
    for k in SAVE_ORDER:
        if k not in ans:
            continue
        mg.write_json(words, {k: ans[k]})
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            save(argparse.Namespace(run=path, answers_file=str(words)))
        lines = buf.getvalue().splitlines()
        n += any(x.startswith("Saved.") for x in lines)
        said += [x for x in lines if x.startswith(("FIX ", "Date read:"))]
    words.unlink(missing_ok=True)
    print("Brought in {} answers from the block into {}".format(n, path))
    for x in said:
        print(x)
    run = load(path)
    if year and year != run.get("year"):
        print("The block is headed for {}, and the saved plan is for {}. Say so, and ask whether the goal's date still holds.".format(year, run.get("year")))
    count = DAYS_LINE.fullmatch(" ".join(found.get("days", [])).strip())  # held above to a plain count: the first number on a line of words is never taken for one
    if count and count.group(1) and int(count.group(1)) > 0:  # the days done in plain chat are kept: as a count, since the block holds no date for each
        import mentor_log as ml
        lp = Path(path).parent / "log-year-plan.json"
        try:
            log = ml.load(lp) if lp.exists() else {"version": 1, "practice": "year-plan", "start": mt.today().isoformat(), "rest": [], "entries": {}, "asks": {}}
        except ValueError:
            log = None
        if log is not None and not log.get("entries") and not log.get("carried"):
            log["carried"] = {"done": int(count.group(1)), "on": mt.today().isoformat()}
            ml.save(lp, log)
            print("Brought in: {} done before today, as the block counts them. They are kept as a count, with no date for each, and each check-in from now on adds to it. Say so once.".format(ml.days(int(count.group(1)))))
    if found.get("last"):  # said back, and not written to the log: the block gives that day no date the log could file it under
        print("The last check-in, as the block has it: {}".format(mt.one_line(" ".join(found["last"]))[:300]))
        print("That line is only said back here. It is not written to the log, which keeps the count of days and nothing else from the block. If it names a task for the next day, say the task back "
              "and ask whether it still stands; it is written down when the person next checks in.")
    print("NEXT: " + mt.tell("Ask none of the questions again. {}Read the answers for what the person means and record your reading, then the draft review. Show the plan once as the block had it "
                             'and ask only: "Is this still right?" On a yes, save {{"reviewed": true}} alone, then make the page. To go on to the full plan: python3 mentor_run.py finish --run {}'
                             .format("Settle each FIX line above with the person first, and save that answer again. " if any(x.startswith("FIX") for x in said) else "", path)))
    return 0


# ---- the page, laid out from the run -------------------------------------------------------------------------------------
# Every page of every tool is built here from the run and from nothing else. The fixed words are below, in English, and a
# Spanish run reads them through ES (and the ES table of the tool's own mentor_defs.py). A line the person did not say and
# that is not in these tables cannot be on a page: `page` refuses a page file that differs from what this lays out.
ES = {
    "{} to {}": "De {} a {}", "{}: {}": "{}: {}", "On my plate": "Lo que tengo pendiente", "A tasks": "Tareas A", "How long it took last time": "Cu\u00e1nto tom\u00f3 la \u00faltima vez",
    "The time I am keeping for it": "El rato que le aparto", "Why this one": "Por qu\u00e9 esta", "When": "Cu\u00e1ndo", "My sort, A to E": "Mi orden, de la A a la E", "Task": "Tarea", "Letter": "Letra",
    "A, first": "A, primero", "A must do": "A hay que hacerla", "B should do": "B convendr\u00eda", "C nice to do": "C ser\u00eda bueno", "D hand off": "D delegar", "E drop": "E soltar",
    "Handed off": "Delegado", "To": "A qui\u00e9n", "By": "Para cu\u00e1ndo", "My next action": "Mi siguiente paso", "My if-then line": "Mi frase si-entonces", "Done when:": "Listo cuando:",
    "What may get in the way:": "Lo que me puede frenar:", "What comes next": "Lo que sigue", "Where this comes from": "De d\u00f3nde viene esto", "Mine to decide, in my own time": mg.MINE_ES,
    "Also in my words": "Tambi\u00e9n en mis palabras", "Assumed, and not yet said by me": "Supuesto, todav\u00eda no dicho por m\u00ed", "Assumed:": "Supuesto:",
    "Everything here is in my own words except the headings and the sources.": "Todo aqu\u00ed est\u00e1 en mis palabras, menos los t\u00edtulos y las fuentes.", "Next: {}.": "Lo que sigue: {}.",
    "The idea is taught in full in {}'s {}.": "La idea se ense\u00f1a completa en {1} de {0}.", "This lesson draws on {}.": "Esta lecci\u00f3n se apoya en {}.",
    "My next action, for {}.": "Mi siguiente paso, para el {}.", "Part": "Parte", "In my words": "En mis palabras",
    "My own clearest hours, the honest size from last time and the if-then line are this tool's own structure.": "Mis horas m\u00e1s despejadas, el tama\u00f1o honesto de la \u00faltima vez y la frase si-entonces son estructura propia de esta herramienta.",
    "My own clearest hours and the if-then line are this tool's own structure.": "Mis horas m\u00e1s despejadas y la frase si-entonces son estructura propia de esta herramienta.",
    "Looked at": "Lo que revis\u00e9", "Would start again": "Volver\u00eda a empezar", "Would not": "No volver\u00eda", "Undecided": "No lo s\u00e9", "What I looked at": "Lo que revis\u00e9",
    "Where I stand today": "D\u00f3nde estoy hoy", "Yes. I would start it again.": "S\u00ed. La volver\u00eda a empezar.", "Undecided.": "Sin decidir.", "Mine to decide, in my own time.": "M\u00edo para decidir, a mi tiempo.",
    "Stop.": "Parar.", "Hand off.": "Delegar.", "Shrink.": "Reducir.", "Renegotiate.": "Renegociar.", "On trial.": "A prueba.", "My stop-doing list": "Mi lista de cosas que dejo de hacer",
    "On trial": "A prueba", "Minimum result:": "Resultado m\u00ednimo:", "By:": "Para el:", "If it is missed:": "Si no se logra:", "First steps out": "Primeros pasos para salir",
    "Who I can talk to:": "Con qui\u00e9n puedo hablarlo:", "Parked for another sitting": "En espera para otra sesi\u00f3n", "Where the freed time or money goes": "Ad\u00f3nde va lo liberado",
    "The choices for a no, the cost of staying, the trial and the if-then line are this tool's own structure.": "Las opciones para un no, el costo de seguir, la prueba y la frase si-entonces son estructura propia de esta herramienta.",
    "{} I would not start again today.": "{} que no volver\u00eda a empezar hoy.", "one thing": "Una cosa", "{} things": "{} cosas", " My first step out is for {}.": " Mi primer paso para salir es el {}.",
    "{} I looked at today, and where I stand on each.": "{} que revis\u00e9 hoy, y d\u00f3nde estoy con cada una.",
    "The event": "Lo que pas\u00f3", "What I can act on, and what I cannot change": "Sobre qu\u00e9 puedo actuar, y qu\u00e9 no puedo cambiar", "I can act on": "Puedo actuar sobre", "I cannot change": "No puedo cambiar",
    "Then, and next": "Entonces, y ahora", "Then": "Entonces", "My response": "Mi respuesta", "The outcome": "El resultado", "The outcome I got": "El resultado que tuve", "The outcome I want": "El resultado que quiero",
    "Three other responses": "Otras tres respuestas", "To do:": "Para hacer:", "To say:": "Para decir:", "To think:": "Para pensar:",
    "The sort into what I can act on and what I cannot change is this tool's own structure.": "La separaci\u00f3n entre lo que puedo cambiar y lo que no es estructura propia de esta herramienta.",
    "Asks written": "Peticiones escritas", "Asks made": "Peticiones hechas", "Yes": "S\u00ed", "No": "No", "Waiting": "En espera", "Answer": "Respuesta", "Smaller ask:": "La petici\u00f3n m\u00e1s chica:",
    "My response then": "Mi respuesta entonces", "Each ask": "Cada petici\u00f3n", "Who": "Qui\u00e9n", "The ask": "La petici\u00f3n", "How": "C\u00f3mo", "If it is a no": "Si es un no", "The words": "Las palabras",
    "Ask {}": "Petici\u00f3n {}", "What I want and have not asked for": "Lo que quiero y no he pedido", "What a no costs": "Lo que cuesta un no", "My guess before asking:": "Mi c\u00e1lculo antes de pedir:",
    "People usually guess too low for direct requests. That finding comes from studies of small favors, so it is no promise on a big ask.":
        "La gente suele calcular de menos cuando pide algo de frente. Ese hallazgo viene de estudios sobre favores peque\u00f1os, as\u00ed que no promete nada para una petici\u00f3n grande.",
    "The five parts of each ask, the guess out of 10 and the count are this tool's own structure. These are my words to use. Nothing was sent for me.":
        "Las cinco partes de cada petici\u00f3n, el c\u00e1lculo sobre 10 y la cuenta son estructura propia de esta herramienta. Estas son mis palabras para usar. No se envi\u00f3 nada por m\u00ed.",
    "This page is not legal, tax, medical or financial advice. A licensed professional is the person to ask.": "Esta p\u00e1gina no es asesor\u00eda legal, fiscal, m\u00e9dica ni financiera. Un profesional con licencia es la persona a quien preguntar.",
    "My monthly income": "Mi ingreso mensual", "A typical month": "Un mes t\u00edpico", "Tax jar, first": "Frasco de impuestos, primero", "Left for the six jars": "Queda para los seis frascos", "My jars, each month": "Mis frascos, cada mes",
    "Jar": "Frasco", "Amount": "Cantidad", "Tax jar, set aside first": "Frasco de impuestos, se aparta primero", "{} percent": "{} por ciento", "before tax": "antes de impuestos", "after tax": "despu\u00e9s de impuestos",
    "The next action and the if-then line are this tool's own structure.": "El siguiente paso y la frase si-entonces son estructura propia de esta herramienta.",
    "The Zero-Based Audit when the list was too long for one day; My Year Plan when there is no goal behind the task":
        "Auditor\u00eda base cero cuando la lista era demasiado larga para un d\u00eda; Mi Plan del A\u00f1o cuando no hay una meta detr\u00e1s de la tarea",
    "Frog of the Day for the first step out; SOP Creator or Hiring Kit for a hand off; Cash Check for an expense":
        "Mi rana del d\u00eda para el primer paso de salida; SOP Creator o Hiring Kit para delegar; Cash Check para un gasto",
    "The Ask List when the response you chose is a request; otherwise Frog of the Day in Brian Tracy Methods":
        "Mi lista de peticiones cuando la respuesta que elegiste es una petici\u00f3n; si no, Mi rana del d\u00eda en M\u00e9todos de Brian Tracy",
    "Sales Conversations or Bring Them Back when the asks are to customers; otherwise the E + R = O Reframe":
        "Sales Conversations o Bring Them Back cuando las peticiones son a clientes; si no, el Replanteo E + R = O",
    "Brian Tracy Methods": "M\u00e9todos de Brian Tracy", "Frog of the Day": "Mi rana del d\u00eda", "Zero-Based Audit": "Auditor\u00eda base cero", "E + R = O Reframe": "Replanteo E + R = O", "The Ask List": "Mi lista de peticiones",
}
MENTORS = {"brian-tracy": "Brian Tracy", "jack-canfield": "Jack Canfield", "harv-eker": "T. Harv Eker"}
CODES = {"stop": "Stop.", "hand off": "Hand off.", "shrink": "Shrink.", "renegotiate": "Renegotiate.", "keep on trial": "On trial."}
COUNT_ES = ("", "Una cosa", "Dos cosas", "Tres cosas", "Cuatro cosas", "Cinco cosas")
COUNT_EN = ("", "One thing", "Two things", "Three things", "Four things", "Five things")


def tool_defs():
    """The tool's own table (mentor_defs.py, beside the scripts), or None where there is none."""
    try:
        import mentor_defs
        return mentor_defs
    except ImportError:
        return None


# A card's Source line on a Spanish page: the words around each title are Spanish, and the title of a program, a book, a
# worksheet or a lesson keeps its own language. No native reader has checked these yet.
SOURCE_ES = [(re.compile(a, re.I), b) for a, b in (
    (r"live talks \((\d{4}) to (\d{4})\)", r"charlas en vivo (\1 a \2)"), (r"business seminar recording", "grabaci\u00f3n de un seminario de negocios"), (r"One-Day MBA audio program", "programa de audio One-Day MBA"),
    (r"\(first edition\)", "(primera edici\u00f3n)"), (r"\bchapter (\d+)", "cap\u00edtulo \\1"), (r"\bDay (\d+) activity page", "p\u00e1gina de actividades del d\u00eda \\1"), (r"\bDay (\d+) audio", "audio del d\u00eda \\1"),
    (r"\bModule (\d+) and Module (\d+) workbooks", "cuadernos de los m\u00f3dulos \\1 y \\2"), (r"\bModule (\d+) workbook", "cuaderno del m\u00f3dulo \\1"), (r"\bModule (\d+) video", "video del m\u00f3dulo \\1"),
    (r"\bModule (\d+) Lesson (\d+)", "m\u00f3dulo \\1, lecci\u00f3n \\2"), (r"\bModule (\d+) Video ([\d.]+)", "m\u00f3dulo \\1, video \\2"), (r"\bWorksheet (\d+)", r"hoja de trabajo \1"),
    (r"(?<=, )([^,]+?) course(?=,|$)", r"curso \1"), (r"\bClip (\d+)", r"clip \1"), (r"\bWeb Class\b", "clase web"), (r"\bTactics ([\d, ]+) and (\d+)", "t\u00e1cticas \\1 y \\2"),
    (r"talk at NAC Sydney 2011 \(money blueprint segment\)", "pl\u00e1tica en NAC Sydney 2011 (segmento del patr\u00f3n del dinero)"), (r"October 2025 \(declaration segments\)", "octubre de 2025 (segmentos de declaraciones)"),
    (r"\(May 2014\)", "(mayo de 2014)"), (r"; also the idea of his book", "; tambi\u00e9n la idea de su libro"), (r"plan every day in advance", "planear cada d\u00eda por adelantado"),
    (r"the two review questions", "las dos preguntas de repaso"), (r"the ten-goal exercise", "el ejercicio de las diez metas"), (r"the major definite purpose", "el prop\u00f3sito principal definido"),
    (r"planning sheet for the major goal", "hoja de planeaci\u00f3n de la meta principal"), (r"the Law of Three", "la Ley de Tres"), (r"zero-based thinking workbook exercise", "ejercicio del cuaderno sobre pensar desde cero"),
    (r"zero-based thinking", "pensar desde cero"), (r"application questions", "preguntas de aplicaci\u00f3n"), (r"(?<=, )how to ask$", "c\u00f3mo pedir"), (r"(?<=, )rejection$", "el rechazo"),
    (r"the feedback question", "la pregunta de retroalimentaci\u00f3n"), (r"the breakthrough goal", "la meta principal del a\u00f1o"), (r"(?<=, )101 goals$", "101 metas"), (r"the Rule of Five", "la Regla de Cinco"),
    (r"creating your own declaration", "crear tu propia declaraci\u00f3n"), (r",? and (?=[A-Z0-9a-z])", " y "))]


def source_es(source):
    """A card's Source line as a Spanish page prints it."""
    out = str(source)
    for rx, to in SOURCE_ES:
        out = rx.sub(to, out)
    return out


def with_tally(run, path):
    """The run of an Ask List with the asks of that list that were made, read from the count kept beside it (log-asks.json):
    {"1": "yes", "1s": "no"} by row. The page shows them, so logging an ask and making the page again brings it up to date.
    Nothing is written to the run."""
    log = Path(path).parent / "log-asks.json"
    if run.get("tool") != "asks" or not log.is_file():
        return run
    try:
        asks = json.loads(log.read_text(encoding="utf-8-sig")).get("asks") or {}
    except (OSError, ValueError, AttributeError):
        return run
    own = Path(path).stem[len("asks-"):] + "-"
    rows = {k[len(own):]: v.get("result") for k, v in asks.items() if isinstance(v, dict) and k.startswith(own) and re.fullmatch(r"\d+s?", k[len(own):])}
    return dict(run, tally=rows) if rows else run


def page_file(run, page):
    """The file name to suggest for the finished page: the page's own title in a Spanish run, so a Spanish page is not saved under an English name."""
    if run.get("lang") == "es" and isinstance(page.get("tool"), str) and page["tool"].strip():
        return re.sub(r'[\\/:*?"<>|]', "", page["tool"]).strip() + ".html"
    return run.get("page", "page.html")


def at(ans, path, skipped=()):
    """The lines of words saved at a key or at key.part, in order; none when that question was skipped."""
    if path in skipped or path.split(".")[0] in skipped:
        return []
    v = ans
    for k in path.split("."):
        v = v.get(k) if isinstance(v, dict) else None
    return [t.strip() for _, t in mt.strings(v)] if v is not None else []


def a_table(title, columns, rows, **more):
    """A table, or the same lines as plain text when a cell is longer than a table cell holds: no answer is cut to fit."""
    rows = [r for r in rows if any(str(c).strip() for c in r)]
    if rows and all(len(str(c)) <= 900 for r in rows for c in r) and len(rows) <= 200:
        return dict({"block": "table", "title": title, "columns": columns, "rows": rows}, **more)
    return dict({"block": "text", "title": title, "text": "\n\n".join("\n".join("**{}:** {}".format(c, x) for c, x in zip(columns, r) if str(x).strip()) for r in rows)}, **more)


def tool_page(run, defs=None):
    """The page file of Frog of the Day, the Zero-Based Audit, the Reframe, the Ask List or a Harv Eker lesson, from the run."""
    ans, es, tool = run.get("answers") or {}, run.get("lang") == "es", run.get("tool")
    words = dict(ES, **(getattr(defs, "ES", None) or {}))
    T = lambda s: words.get(s, s) if es else s  # noqa: E731
    skipped = set(run.get("skipped") or [])
    def g(path):
        got = at(ans, path, skipped)
        if path == "start_date" and got:  # day 1 of a practice is printed as the date it was read as: "tomorrow" is not true the day after
            first = mt.run_day(run, ans.get("start_date", ""))[0]
            return [(lambda d: d[:1].upper() + d[1:])(mt.plain_date(first, es, False, True))] if first else got
        return got
    one = lambda path: " ".join(g(path))  # noqa: E731
    lines = lambda xs: xs[0] if len(xs) == 1 else "\n".join("- " + x for x in xs)  # noqa: E731
    act = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}
    day, clock = mt.run_day(run, act.get("by", ""))[0], mg.clock_words(act.get("by", ""))
    when = (mt.plain_date(day, es, False, True) if day else str(act.get("by", "")).strip()) + (" " + clock if clock and day else "")
    when, do = when[:1].upper() + when[1:], str(act.get("do", "")).strip()
    line = run.get("if_then_page") or (ans.get("if_then") if isinstance(ans.get("if_then"), str) else "")
    keep = mt.keep_only(run)
    page = {"tool": T(run.get("title", "")), "business": ans.get("business") if isinstance(ans.get("business"), str) else "", "language": "es" if es else "en", "date": run.get("date", ""),
            "headline": do, "lede": T("My next action, for {}.").format(when[:1].lower() + when[1:] if es else when), "tone": "calm", "figures": [],
            "picture": {"block": "shift", "before": T("My next action"), "after": T("Done when:").rstrip(":") if keep or not line else T("My if-then line"),
                        "rows": [{"before": "{}: {}".format(when, do), "after": str(act.get("done_when", "")) if keep or not line else line}]}, "sections": []}
    add = page["sections"].append
    mine = [r for r in mt.rows_in(ans, "mine") if not mt.empty(r.get("words"))]
    spec = next((t.get("layout") for t in getattr(defs, "TOOLS", []) if t.get("id") == tool), None) or {}
    ours, end = T(spec.get("ours") or "The next action and the if-then line are this tool's own structure."), [T(x) for x in spec.get("end") or []]
    if tool == "frog":
        sort = ans.get("sort_ok") if isinstance(ans.get("sort_ok"), dict) else {}
        start, stop, task, size = one("block.start"), one("block.end"), one("one_task.task"), one("size")
        block = T("{} to {}").format(start, stop) if start and stop else ""
        page.update(headline="{}: {}".format(block, task) if block and task else task or do, lede=one("one_task.payoff"))
        page["figures"] = [f for f in ({"label": T("On my plate"), "value": len(g("list"))}, {"label": T("A tasks"), "value": len(at(sort, "A"))}) if f["value"]]
        kept = block + (", " + one("block.guard") if one("block.guard") else "")
        if block and (size or one("one_task.payoff")):
            page["picture"] = {"block": "shift", "before": T("How long it took last time" if size else "Why this one"), "after": T("The time I am keeping for it" if size else "When"),
                               "rows": [{"before": size or one("one_task.payoff"), "after": kept}]}
        names = {"A": "A must do", "B": "B should do", "C": "C nice to do", "D": "D hand off", "E": "E drop"}
        rows = [[x, T("A, first" if k == "A" and mt.key(x) == mt.key(task) else names[k])] for k in "ABCDE" for x in at(sort, k)]
        add(a_table(T("My sort, A to E"), [T("Task"), T("Letter")], sorted(rows, key=lambda r: r[1] != T("A, first"))))
        def due(by):  # "today at 3:00" is printed as its date, since a page is read on another day; a day already written as a date stays as typed
            d = mt.run_day(run, by)[0] if by else None
            if not d or mt.plain_date(d, es, False).lower() in by.lower():
                return by
            said = mt.plain_date(d, es, False, True)
            return said[:1].upper() + said[1:] + (" " + mg.clock_words(by) if mg.clock_words(by) else "")
        handed = [[" ".join(at(h, k)) for k in ("do", "who")] + [due(" ".join(at(h, "by")))] for h in mt.rows_in(sort, "handed")]
        add(a_table(T("Handed off"), [T("Task"), T("To"), T("By")], handed))
        ours = T("My own clearest hours, the honest size from last time and the if-then line are this tool's own structure." if size else "My own clearest hours and the if-then line are this tool's own structure.")
    elif tool == "audit":
        held = {mt.key(r.get("item")) for r in mt.rows_in(ans, "mine")}
        by_item = lambda k: {mt.key(r.get("item")): r for r in mt.rows_in(ans, k)}  # noqa: E731
        verdicts, choice, cost, steps, freed = mt.rows_in(ans, "verdicts"), by_item("decisions"), by_item("cost"), mt.rows_in(ans, "first_step"), by_item("freed")
        code = lambda r: str(r.get("decision", "")).strip().lower()  # noqa: E731
        count = lambda v: sum(1 for r in verdicts if str(r.get("verdict", "")).strip().lower() == v and mt.key(r.get("item")) not in held)  # noqa: E731
        page["figures"] = [f for f in ({"label": T("Looked at"), "value": len(verdicts)}, {"label": T("Would start again"), "value": count("yes")},
                                       {"label": T("Would not"), "value": count("no")}, {"label": T("Undecided"), "value": count("undecided")}) if f["value"]]
        dated = sorted(d for d in (mt.run_day(run, r.get("by", ""))[0] for r in steps) if d)
        n = count("no")
        some = (COUNT_ES if es else COUNT_EN)[n] if n < 6 else T("{} things").format(n)
        if n:
            page["headline"] = T("{} I would not start again today.").format(some) + (T(" My first step out is for {}.").format(mt.plain_date(day or dated[0], es, False, True)) if dated else "")  # the day of the action chosen to come first, so the headline and the line under it agree
        else:
            m = len(verdicts)
            page["headline"] = T("{} I looked at today, and where I stand on each.").format((COUNT_ES if es else COUNT_EN)[m] if m < 6 else T("{} things").format(m))
        page["lede"] = "{}: {}".format(when, do)
        stand = []
        for r in verdicts:
            k, v, c = mt.key(r.get("item")), str(r.get("verdict", "")).strip().lower(), choice.get(mt.key(r.get("item"))) or {}
            stand.append({"before": str(r.get("item", "")), "after": T("Mine to decide, in my own time.") if k in held else T("Yes. I would start it again.") if v == "yes" else
                          str(c.get("words") or "").strip() or T(CODES.get(code(c), "Undecided."))})
        if stand:
            page["picture"] = {"block": "shift", "before": T("What I looked at"), "after": T("Where I stand today"), "rows": stand}
        acted = [r for r in mt.rows_in(ans, "decisions") if code(r) in ("stop", "hand off", "shrink") and mt.key(r.get("item")) not in held]
        add({"block": "text", "title": T("My stop-doing list"), "text": "\n".join("- **{}.** {} {}".format(str(r.get("item", "")).rstrip("."), T(CODES[code(r)]), str((freed.get(mt.key(r.get("item"))) or {}).get("goes_to", ""))).rstrip() for r in acted)})
        rest = [r for r in mt.rows_in(ans, "freed") if mt.key(r.get("item")) not in held | {mt.key(x.get("item")) for x in acted} and not mt.empty(r.get("goes_to"))]  # a renegotiated item frees time too, and is on no stop-doing list
        add({"block": "text", "title": T("Where the freed time or money goes"), "text": "\n".join("- **{}.** {}".format(str(r.get("item", "")).rstrip("."), r["goes_to"]) for r in rest)})
        trial = [r for r in mt.rows_in(ans, "decisions") if code(r) == "keep on trial" and mt.key(r.get("item")) not in held]
        add({"block": "text", "title": T("On trial"), "text": "\n\n".join("**{}.** {}\n\n".format(str(r.get("item", "")).rstrip("."), r.get("words", "")) + "\n".join(
            "- {} {}".format(T(label), mt.plain_date(mt.run_day(run, r[k])[0], es) if k == "by" and mt.run_day(run, r[k])[0] else r[k])
            for label, k in (("Minimum result:", "minimum"), ("By:", "by"), ("If it is missed:", "if_missed")) if not mt.empty(r.get(k))) for r in trial)})
        out = sorted((r for r in steps if mt.key(r.get("item")) not in held and not mt.empty(r.get("step"))), key=lambda r: str(mt.run_day(run, r.get("by", ""))[0] or "9"))
        moves = [dict({"do": str(r["step"])}, **({"why": str(cost[mt.key(r.get("item"))]["cost"])} if not mt.empty((cost.get(mt.key(r.get("item"))) or {}).get("cost")) else {}),
                      **({"by": mt.plain_date(mt.run_day(run, r["by"])[0], es, False, True)} if mt.run_day(run, r.get("by", ""))[0] else {})) for r in out]
        if moves:
            add({"block": "moves", "title": T("First steps out"), "moves": moves})
        rows = [r for r in mt.rows_in(ans, "mine") if not mt.empty(r.get("item"))]
        add({"block": "text", "title": T("Mine to decide, in my own time"), "text": "\n\n".join("**{}.** {}\n\n{} {}".format(str(r["item"]).rstrip("."), r.get("words", ""), T("Who I can talk to:"), r.get("talk_to", "")) for r in rows)})
        add({"block": "text", "title": T("Parked for another sitting"), "text": "\n".join("- " + x for x in g("parked"))})
        ours, end, mine = T("The choices for a no, the cost of staying, the trial and the if-then line are this tool's own structure."), [mt.NOT_ADVICE[es]], []
    elif tool == "reframe":
        add({"block": "text", "title": T("The event"), "text": one("event")})
        a, b = g("sort.act"), g("sort.cannot")
        add(a_table(T("What I can act on, and what I cannot change"), [T("I can act on"), T("I cannot change")], [[a[i] if i < len(a) else "", b[i] if i < len(b) else ""] for i in range(max(len(a), len(b)))]))
        add(a_table(T("Then, and next"), [T("Part"), T("In my words")], [[T("My response then"), one("response")], [T("The outcome I got"), one("outcome_got")], [T("The outcome I want"), one("outcome_wanted")]]))
        add({"block": "text", "title": T("Three other responses"), "text": "\n\n".join("{} {}".format(T(label), one("other_responses." + k)) for label, k in (("To do:", "do"), ("To say:", "say"), ("To think:", "think")) if one("other_responses." + k))})
        ours = T("The sort into what I can act on and what I cannot change is this tool's own structure.")
    elif tool == "asks":
        plan = mt.rows_in(ans, "plan")
        tally = run.get("tally") if isinstance(run.get("tally"), dict) else {}  # the asks of this list that were made, from the count kept beside it: {"1": "yes", "1s": "no"}
        got = list(tally.values())
        page["figures"] = [{"label": T(label), "value": n} for label, n in (("Asks made", len(got)), ("Yes", got.count("yes")), ("No", got.count("no")), ("Waiting", got.count("waiting") + got.count("asked")))] if got else \
            [f for f in [{"label": T("Asks written"), "value": len(plan) or len(g("asks"))}] if f["value"]]
        said = {"yes": T("Yes"), "no": T("No"), "waiting": T("Waiting"), "asked": T("Waiting")}
        answer = lambda n: ". ".join(x for x in (said.get(tally.get(str(n)), ""), (T("Smaller ask:") + " " + said[tally[str(n) + "s"]]) if tally.get(str(n) + "s") in said else "") if x)  # noqa: E731
        add({"block": "text", "title": T("What I want and have not asked for"), "text": lines(g("wants")) if g("wants") else ""})
        add(a_table(T("Each ask"), [T("Who"), T("The ask"), T("How"), T("By"), T("If it is a no")] + ([T("Answer")] if got else []),
                    [[" ".join(at(r, k)) for k in ("who", "ask", "how", "by", "smaller")] + ([answer(n)] if got else []) for n, r in enumerate(plan, 1)]))
        if g("asks"):
            add({"block": "copy", "title": T("The words"), "pieces": [{"kind": "plain", "name": T("Ask {}").format(n), "body": x} for n, x in enumerate(g("asks"), 1)]})
        cost = "\n\n".join(x for x in (one("cost_of_no"), (T("My guess before asking:") + " " + one("guess")) if one("guess") else "") if x)
        add({"block": "text", "title": T("What a no costs"), "text": cost, "note": T("People usually guess too low for direct requests. That finding comes from studies of small favors, so it is no promise on a big ask.")})
        ours = T("The five parts of each ask, the guess out of 10 and the count are this tool's own structure. These are my words to use. Nothing was sent for me.")
    else:  # a lesson: its own layout table says which answer goes where
        head = one(spec.get("head", ""))
        page["headline"] = head or do
        lede = " ".join(x for p in spec.get("lede") or [] for x in g(p))
        if head and lede:
            page["lede"] = (T(spec["lede_says"]) + " " if spec.get("lede_says") else "") + lede
        elif not head:
            page["lede"] = T("My next action, for {}.").format(when[:1].lower() + when[1:] if es else when)
        else:
            page["lede"] = "{}: {}".format(when, do)
        page["figures"] = [{"label": T(label), "value": one(p)} for label, p in spec.get("figures") or [] if one(p) and len(one(p)) <= 60]
        j = run.get("jars") if isinstance(run.get("jars"), dict) else None
        if tool == "jars" and j:
            money = lambda n: "${:,}".format(int(n))  # noqa: E731
            said = one("monthly_take_home.amount")  # a month the person called typical, normal or average is labeled as one
            some = mt.TYPICAL.search(said) or re.search(r"\bnormal(?:ly|mente)?\b|\baverage\b|\bpromedio\b", said, I)
            page["figures"] = [{"label": T("A typical month" if some else "My monthly income"), "value": money(j["income"]), "note": T("before tax" if j.get("gross") else "after tax")}]
            if j.get("gross") and j.get("tax_pct") is not None:
                page["figures"] += [{"label": T("Tax jar, first"), "value": money(j["tax"]), "note": T("{} percent").format("{:g}".format(j["tax_pct"]))}, {"label": T("Left for the six jars"), "value": money(j["to_split"])}]
            name = lambda x: "{} ({})".format(x["name"], mg.JARS_ES[x["name"]]) if es and x["name"] in mg.JARS_ES else x["name"]  # noqa: E731
            page["picture"] = {"block": "bars", "unit": "$", "bars": [{"name": name(x), "value": x["amount"], "note": T("{} percent").format(x["percent"])} for x in j["jars"]]}
            rows = ([[T("Tax jar, set aside first"), money(j["tax"])]] if j.get("gross") and j.get("tax_pct") is not None else []) + [[name(x), money(x["amount"])] for x in j["jars"]]
            add({"block": "table", "title": T("My jars, each month"), "columns": [T("Jar"), T("Amount")], "rows": rows,
                 "note": JAR_ROUND[es] + (" " + mt.TAX_ASK[es] if j.get("gross") and j.get("tax_pct") is None else "")})
        pic = spec.get("pic")
        if pic:
            add(a_table(T(pic[0]), [T(pic[1]), T(pic[2])], [[" ".join(x for p in pic[3] for x in g(p)), " ".join(x for p in pic[4] for x in g(p))]]))
        for sec in spec.get("secs") or []:
            kind, title = sec[0], T(sec[1])
            if kind == "text":
                add({"block": "text", "title": title, "text": "\n\n".join(lines(g(p)) for p in sec[2] if g(p))})
            elif kind == "parts":
                add(a_table(title, [T("Part"), T("In my words")], [[T(label), "; ".join(g(p))] for label, p in sec[2] if g(p)]))
            elif kind == "rows":
                add(a_table(title, [T(c) for c in sec[2]], [[x, T(label)] for p, label in sec[3] for x in g(p)]))
            elif kind == "zip":
                cols = [g(p) for p in sec[3]]
                add(a_table(title, [T(c) for c in sec[2]], [[c[i] if i < len(c) else "" for c in cols] for i in range(max([len(c) for c in cols] or [0]))]))
            elif kind == "copy" and g(sec[2]):
                add({"block": "copy", "title": title, "pieces": [{"kind": "plain", "body": "\n\n".join(g(sec[2]))}], "note": T(sec[3])})
    page["sections"][:] = [b for b in page["sections"] if b.get("text") or b.get("rows") or b.get("moves") or b.get("pieces")]
    shown = mt.key(" ".join(t for _, t in mt.strings(page)))
    labels = {f["key"]: f.get("label") or f["key"] for f in run.get("fields") or []}
    for k, label in labels.items():  # nothing the person answered is left off: an answer the layout has no place for is printed under its own question
        left = [x for w, x in mt.strings(ans.get(k), k) if k not in skipped and k not in ("next_action", "mine") and w.split(" > ")[-1] not in ("verdict", "decision")
                and not (tool == "audit" and w.split(" > ")[-1] == "by") and mt.key(x) and mt.key(x) not in shown and not ((k == "start_date" or (tool == "frog" and w.split(" > ")[-1] == "by")) and mt.run_day(run, x)[0])]  # day 1, and the day a task was handed off for, are on the page as their dates
        if left:
            add({"block": "text", "title": T(label), "text": lines(left)})
    if mine:
        add({"block": "text", "title": T("Mine to decide, in my own time"), "text": "\n\n".join("{}\n\n{} {}".format(r["words"], mg.TALK_TO[es], r.get("talk_to", "")) for r in mine) + "\n\n" + mt.NOT_ADVICE[es]})
    hurdle = ans.get("obstacle") if isinstance(ans.get("obstacle"), str) and "obstacle" not in skipped else ""
    above = page["picture"].get("after") == T("My if-then line")  # the if-then line is already beside the next action at the top, so it is not printed a second time
    parts = ["**{}:** {}".format(when, do), "{} {}".format(T("Done when:"), act.get("done_when", ""))] + ([] if keep else ([] if above else [line]) + (["{} {}".format(T("What may get in the way:"), hurdle)] if hurdle.strip() else []))
    add({"block": "text", "title": T("What comes next" if keep or not line else "My next action"), "text": "\n\n".join(p for p in parts if p.strip())})
    credit = "\n".join("- " + (source_es(s) if es else s) for s in dict.fromkeys(c["source"] for c in mt.due_credits(run)))
    if run.get("money") or isinstance(run.get("jars"), dict):
        end.append(mt.S7_ES if es else mt.S7)
    if (run.get("safety") or {}).get("reading") == "no-advice" and tool != "audit" and not (mt.NO_ADVICE_LINE.search(" ".join(end)) and mt.WHO.search(" ".join(end))):
        end.append(T("This page is not legal, tax, medical or financial advice. A licensed professional is the person to ask."))
    add({"block": "text", "title": T("Where this comes from"), "text": "\n\n".join(x for x in [credit, ours] + end if x)})
    nxt = T(run.get("next", "")).rstrip(".")
    deeper = (T("This lesson draws on {}.") if run.get("skill") == "harv-eker" else T("The idea is taught in full in {}'s {}.")).format(*([T(run["deeper"])] if run.get("skill") == "harv-eker" else [MENTORS.get(run.get("skill"), ""), mt.CREDIT_ES.get(run["deeper"], run["deeper"]) if es else run["deeper"]])) if run.get("deeper") else ""
    page["foot"] = " ".join(x for x in (T("Everything here is in my own words except the headings and the sources."), T("Next: {}.").format(nxt) if nxt else "", deeper) if x)
    if not page["figures"]:
        del page["figures"]
    return page


def lay(run, defs=None):
    """(the page file, notes for the guide): the one layout of a run's page, for every tool. A headline the person asked for
    in place of the tool's own is an answer of the run ("headline"), shown in the draft and judged like every other line. A
    line the guide assumed is printed with the word assumed."""
    es = run.get("lang") == "es"
    page, notes = mg.year_page(run) if run.get("tool") == "year-plan" else (tool_page(run, defs if defs is not None else tool_defs()), [])
    head = (run.get("answers") or {}).get("headline")
    if isinstance(head, str) and head.strip():
        page["headline"] = head.strip()
    if len(page.get("headline") or "") > mg.HEADLINE_MAX:  # up to that length the page sets a long headline in smaller type, and nobody is asked to shorten their goal
        notes = ['The headline is {} characters long, and the top of the page holds about 125. To shorten it, ask the person for a shorter line in their own words and save it: {{"headline": "..."}}. '
                 "It is shown in the draft and reviewed like every other line. Never shorten it yourself.".format(len(page["headline"]))]
    said = [str(x).strip() for x in run.get("assumed") or [] if str(x).strip()]
    if said:
        page["sections"].insert(len(page["sections"]) - 1, {"block": "text", "title": ES["Assumed, and not yet said by me"] if es else "Assumed, and not yet said by me",
                                                            "text": "\n".join("- {} {}".format(ES["Assumed:"] if es else "Assumed:", x) for x in said)})
    return page, notes


# ---- how many sheets a page prints on --------------------------------------------------------------------------------------
# A measure, not a refusal, and an estimate: it reads how wide the words are, never the laid-out page. Each kind of page was
# printed from Chromium at Letter and at A4 with words added to the project's own examples, narrow words ("it is still a
# little") and wide ones ("MAMMOTH WOMEN"), until it went to one more sheet. A count of characters could not tell those apart:
# an Ask List went to a third sheet at 5,085 characters of wide letters and held two at 5,624 of plain ones. So each
# character counts by its width (WIDE, in parts of an ordinary lower-case letter), and FITS holds, for each kind, the sheets
# it is meant to print on and the widest page that still did, below the narrowest that went over. Where one number cannot be
# right both ways (a full plan goes over sooner when the words are added to its seven areas than to one answer), the measure
# warns too often rather than too seldom: of 24 full plans measured in English it warns about 3 that held two sheets, of 22
# in Spanish about 2, and it misses none that went to three. The other kinds never went over in the measure, so their figure
# is the widest page that was printed. A Reframe in Spanish has its own figure (36 pages measured): its fixed words are longer, and
# one that printed on one sheet was warned about. It warns about 8 of those that fit, and misses none that went over.
WIDE = {}
for _chars, _w in (("ijl.,:;'|!", 0.45), (" tfI/\\()[]-\"", 0.54), ("r*", 0.61), ("ckszvxyJ", 0.89), ("abdeghnopqu0123456789$?L_#", 1.0), ("FTZ+=<>~", 1.09), ("ABEKPSVXY&", 1.2), ("CDHNRU", 1.29),
                   ("GOQ", 1.39), ("wm", 1.43), ("M", 1.5), ("W@%", 1.7)):
    for _c in _chars:
        WIDE[_c] = _w
FITS = {"year-plan": (2, 4686), "year-plan es": (2, 4832), "year-plan event": (1, 1754), "year-plan event es": (1, 1885), "frog": (1, 1934), "habit": (1, 2430), "reframe": (1, 2234), "reframe es": (1, 2411), "asks": (2, 4157), "audit": (2, 4064),
        "jars": (2, 2627), "negotiation": (2, 4094)}
FITS_OTHER = (2, 4094)  # any other Harv Eker lesson


def page_size(page):
    """Every character of every line a page file holds."""
    return sum(len(t) for _, t in mt.strings(page))


def wide(text):
    """How wide a line of words is, in ordinary lower-case letters: an M counts for more than an i, and a letter of Chinese, Japanese or Korean for almost two."""
    return sum(WIDE.get(c) or (1.9 if unicodedata.east_asian_width(c) in "WF" else WIDE.get(unicodedata.normalize("NFD", c)[0], 1.0)) for c in text)


def page_width(page):
    """The one number the sheet measure reads: the width of every line a page file holds."""
    return round(sum(wide(t) for _, t in mt.strings(page)))


def sheets_look(run, page):
    """One LOOK line when a page is likely to print on more sheets than its kind is meant to: how many to expect, and the
    person's longest answers, so the guide can offer to shorten one before the person prints. The page is made either way."""
    kind = str(run.get("tool")) + (" event" if run.get("tool") == "year-plan" and run.get("pass") == "event" else "")
    target, fits = FITS.get(kind + " es" if run.get("lang") == "es" and kind + " es" in FITS else kind, FITS_OTHER)
    n = page_width(page)
    if n <= fits:
        return []
    expect = target + -(-(n - fits) // (fits // target))
    longest = sorted(mg.person_leaves(run), key=lambda x: -len(x[1]))[:3]
    return [("sheets", "This page is meant to print on {} and is likely to print on about {}. That is an estimate from how wide its words are ({:,}, where the widest page that fit in the measure was {:,}), and it is set to warn "
             "too often rather than too seldom, so the page may still fit. The longest answers: {}. "
             "Before the person prints, say so once and offer to shorten one of those in their own words (save the shorter answer, and the draft is shown again). It is their choice, and the page is made either way."
             .format("1 sheet" if target == 1 else "{} sheets".format(target), expect, n, fits, "; ".join("{} ({} characters)".format(w, len(t)) for w, t in longest)), "print")]


def kit():
    """The page kit's own checker (show_page.py, beside these scripts or in the shared look folder), or None."""
    import importlib.util
    here = Path(__file__).resolve().parent
    for p in (here / "show_page.py", here.parent / "look" / "show_page.py"):
        if p.is_file():
            try:
                spec = importlib.util.spec_from_file_location("show_page", str(p))
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                return mod
            except Exception:  # noqa: BLE001  a kit that cannot be read is met again by `page`, which runs it
                return None
    return None


LONG = re.compile(r"it is (\d+) characters; keep it to (\d+)")
MANY = re.compile(r"it has (\d+); it takes \d+ to (\d+)")


def page_fix(run, quick=False, defs=None):
    """The FIX lines that would keep this run's page from being made: the page is laid out and held to the page kit's own
    limits, to the run and to the wording rules, here, before the person is asked for a yes. So a run with nothing to fix
    and a yes always makes its page. quick is what a save says at once: an answer too long for its place on the page, or
    one holding a character that cannot be printed. The person's own words are never held to the wording rules: those
    read only the fixed words around them."""
    try:
        page, _ = lay(run, defs)
    except Exception as err:  # noqa: BLE001
        return [] if quick else [("page", "The page could not be laid out from this run ({}). Check the shape of each answer against the tool's question table.".format(type(err).__name__), str(run.get("tool")))]
    fix, k, at_ = [], kit(), dict(mt.strings(page))
    leaves = mg.person_leaves(run)

    def source(where):  # the answer a place on the page was filled from
        text = mt.key(at_.get(where, ""))
        found = [w for w, t in leaves if mt.key(t) and (mt.key(t) in text or text in mt.key(t))]
        return max(found, key=lambda w: len(dict(leaves)[w])) if found and text else where
    for ln in (k.check(page)[0] if k else []):
        where, _, what = ln.partition(": ")
        if where == "business" and not page.get("business"):  # the run check asks for the name in its own words
            continue
        m, n = LONG.search(what), MANY.search(what)
        if m:
            fix.append(("long", "The page holds {} characters in this place, and this answer is {}. Ask the person for a shorter way to say it, in their own words, and save that. "
                        "Do not cut it yourself.".format(m.group(2), m.group(1)), source(where)))
        elif n:
            fix.append(("long", "The page holds {} lines in this place, and there are {}. Ask the person which ones matter most, and save those.".format(n.group(2), n.group(1)), where))
        elif "cannot be printed" in what:
            fix.append(("character", "This answer holds a character that cannot be printed. Save it again, typed plainly.", source(where)))
        elif not quick:
            fix.append(("page", what, where))
    if quick:
        return fix
    held, _, _ = mt.against_run(page, run)
    return fix + held + mt.wording(mg.template_items(page, run), "page", str(run.get("skill", "")) + " " + str(run.get("tool", "")))[0]


def main(argv):
    if argv[:1] == ["version"]:
        print(mt.VERSION)
        print("NEXT: Compare this with the version in SKILL.md; when they differ, set up this tool on this computer again.")
        return 0
    return mt.usage("This file holds parts that mentor_run.py calls. Its only command of its own is version.", "Run: python3 mentor_run.py start, save, reading, draft-review, check, finish, page-json, page, import, credits, list, year, jars or version.")


if __name__ == "__main__":
    mt.finish(main)
