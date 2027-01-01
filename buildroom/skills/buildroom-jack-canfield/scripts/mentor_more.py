#!/usr/bin/env python3
"""Parts of the mentor tools that mentor_run.py calls: the jar amounts, the Frog's time block, the name carried from an
earlier run, the day of the first step against the if-then line, and a plan made in plain chat brought into a saved run.

The jars. One source for money: the income is the person's own figure, rounded to the nearest dollar when it has cents.
Each jar is its share rounded to a whole dollar, never more than one dollar from the exact share, and the jars add up to
the amount split (the largest remainders get the dollars that rounding leaves).

Standard library only. No network. The one command of its own is version.
"""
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
NOT_PLAIN = re.compile(r"(?:^|[\s($])[-\u2212]\s?\$?\d|\d\s?k\b|\b(?:thousand|hundred|million|grand|mil|miles)\b|[\u20ac\u00a3]|\d\.\d{3}(?!\d)|\d,\d{1,2}(?!\d)|\d\s\d{3}\b", I)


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
        if NOT_PLAIN.search(said[0]):
            return mt.report([("jars", "The income answer is written in a way the script will not guess at: a minus sign, words or a short form such as 7.5k or six thousand, a sign for another currency, "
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
    if mg.blank(b.get("start")) or mg.blank(b.get("end")):
        return []
    s, e = minute_of(b["start"]), minute_of(b["end"])
    if not s or not e:
        return [("block", "The block needs two real clock times, such as 8:00 and 9:30. {!r} is not one. Ask once for the time on the clock.".format(mt.one_line(b["start"] if not s else b["end"])[:30]), "block")]
    (s, s_set), (e, e_set) = s, e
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


# ---- the first step's day and the if-then line --------------------------------------------------------------------------
DAY_WORD = re.compile(r"\b(mon|tues|wednes|thurs|fri|satur|sun)day\b|\b(lunes|martes|mi[e\u00e9]rcoles|jueves|viernes|s[a\u00e1]bado|domingo)\b", I)
DAY_NO = {"mon": 0, "tues": 1, "wednes": 2, "thurs": 3, "fri": 4, "satur": 5, "sun": 6, "lunes": 0, "martes": 1, "miercoles": 2, "jueves": 3, "viernes": 4, "sabado": 5, "domingo": 6}


def day_gap(run):
    """FIX lines when the first step's day and the if-then line do not go together: the day was changed after the line was
    built and the line has not been shown again, or, after such a change, the line still names one weekday and the first step is on another."""
    ans = run.get("answers") or {}
    act, line = ans.get("next_action") if isinstance(ans.get("next_action"), dict) else {}, ans.get("if_then")
    if not isinstance(line, str) or mg.blank(line) or mg.blank(act.get("by")):
        return []
    again = 'Show the if-then line with the new day and ask: "Is this still right, or what would you change?" Then save the line again, as they want it: {"if_then": "..."}.'
    if run.get("if_then_stale"):
        return [("if-then", "The first step's day changed after the if-then line was built, so the line may name the old day. " + again, "if_then")]
    when = (run.get("dates") or {}).get(act["by"])
    named = {DAY_NO[(a or b).lower().replace("\u00e9", "e").replace("\u00e1", "a")] for a, b in DAY_WORD.findall(line)}
    if run.get("day_moved") and when and len(named) == 1 and mt.datetime.date.fromisoformat(when).weekday() not in named:
        return [("if-then", "The if-then line names a day of the week, and the first step is on {}. Ask which day is right. ".format(mt.plain_date(when, run.get("lang") == "es", weekday=True)) + again, "if_then")]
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
        if isinstance(name, str) and not mg.blank(name):
            found.append((f.stat().st_mtime, name, run.get("lang") or "en"))
    return max(found)[1:] if found else None


# ---- a plan made in plain chat, brought into a saved run ----------------------------------------------------------------
BLOCK = {"business": ("Name", "Nombre"), "wins": ("Went right last year", "Sali\u00f3 bien el a\u00f1o pasado"), "qualities": ("My two qualities", "Mis dos cualidades"),
         "expression": ("How I use them", "C\u00f3mo las uso"), "purpose": ("Purpose", "Prop\u00f3sito"), "breakthrough": ("Goal", "Meta"), "obstacle": ("In the way", "Obst\u00e1culo"),
         "do": ("First step", "Primer paso"), "by": ("Day", "D\u00eda"), "done_when": ("Done when", "Listo cuando"), "if_then": ("If-then", "Si-entonces"),
         "best_hours": ("Clearest hours", "Mis mejores horas"), "review_slot": ("Weekly review", "Revisi\u00f3n semanal"), "mine": ("Mine to decide", "Lo decido yo"),
         "skipped": ("Skipped", "Saltadas"), "days": ("Days done so far", "D\u00edas cumplidos hasta ahora"), "last": ("Last check-in", "\u00daltimo registro")}
BLOCK_HEAD = ("Paste this when you check in, or to pick up where you stopped:", "Pega esto cuando registres tu d\u00eda, o para seguir donde te quedaste:")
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
        found, lang = read_block(Path(a.block_file).read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError):
        return mt.usage("The block file could not be read.", "Write the block the person pasted to a file under the tool's words folder, as they pasted it, then run import again with --block-file.")
    if not {"breakthrough", "do"} <= set(found):
        return mt.report([("block", "This does not hold a plan's block: there is no line for the goal and the first step ({}: and {}:).".format(BLOCK["breakthrough"][0], BLOCK["do"][0]), "--block-file")], [],
                         "Ask the person to paste the whole block from their plan, from its first line to its last. Nothing was started.")
    lang, out = a.lang or lang, io.StringIO()
    with contextlib.redirect_stdout(out):
        code = start(argparse.Namespace(dir=a.dir, tool="year-plan", date=a.date, year=a.year, lang=lang, **{"pass": "event"}))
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
    skipped = [w.strip() for x in found.get("skipped", []) for w in re.split(r"[,;]", x) if w.strip()]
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
    print("Not brought in: the check-in lines of the block. The saved log starts with the next check-in. Say so once.")
    print("NEXT: " + mt.tell("Ask none of the questions again. {}Read the answers for what the person means and record your reading, then the draft review. Show the plan once as the block had it "
                             'and ask only: "Is this still right?" On a yes, save {{"reviewed": true}} alone, then make the page. To go on to the full plan: python3 mentor_run.py finish --run {}'
                             .format("Settle each FIX line above with the person first, and save that answer again. " if any(x.startswith("FIX") for x in said) else "", path)))
    return 0


def main(argv):
    if argv[:1] == ["version"]:
        print(mt.VERSION)
        print("NEXT: Compare this with the version in SKILL.md; when they differ, set up this tool on this computer again.")
        return 0
    return mt.usage("This file holds parts that mentor_run.py calls. Its only command of its own is version.", "Run: python3 mentor_run.py start, save, reading, draft-review, check, finish, page-json, page, import, credits, list, year, jars or version.")


if __name__ == "__main__":
    mt.finish(main)
