#!/usr/bin/env python3
"""Cash Check: will the shop run out of money in the next 13 weeks, when, by how much, and what to do first.

  cash_check.py new --name "Shop name" --type cafe [--state TX] [--lang es]   start CashCheck/cash.json with nothing assumed
  cash_check.py read FILE [FILE ...] [--yes] [--flip NAME] [--card NAME] [--bank NAME] [--one-time DATE:AMOUNT]
                     [--columns NAME:date=0,desc=1,amount=2]                 read bank, card, Square or QuickBooks exports
  cash_check.py check                                                        what is still missing (FIX) or worth a look (LOOK)
  cash_check.py forecast                                                     CashCheck/Cash_Check.html and a saved forecast
  cash_check.py compare [FILE ...] [--balance 5120 --date 2027-01-05]        the last forecast against what really happened
  cash_check.py factors FILE                                                 use a newer copy of the Census seasonal table
  cash_check.py version

Run it from the folder that holds the Studio File. Money in cash.json is in dollars; the arithmetic is in whole cents.
Raw transactions are never saved. Standard library only; nothing goes online. It gives no tax, legal or lending advice.
"""
import argparse, json, re, sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
try:
    import money_files as mf
    import cash_read as cr
except ImportError as e:
    sys.exit(f"Cash Check needs all of its scripts in one folder ({e}). Set up again.")
from money_files import E, dollars, say_date

VERSION = "1.0"
FOLDER = Path("CashCheck")
WEEKS = 13

# U.S. Census Bureau, combined seasonal, trading-day and holiday factors for retail and food services, 1.000 = an average month.
# https://www.census.gov/retail/mrts/www/nadjusts.txt, last revised December 16, 2026, read December 22, 2026.
# The twelve newest months are kept, one for each calendar month. cash_check.py factors reads a newer copy.
CENSUS = {"revised": "December 16, 2026", "url": "https://www.census.gov/retail/mrts/www/nadjusts.txt", "months": ["2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12", "2027-01"],
          "factors": {
    "722": [.909, 1.028, 1.002, 1.076, 1.020, 1.029, 1.032, .989, 1.033, .955, 1.000, .920],
    "448": [.804, .961, .934, 1.046, .944, .994, 1.030, .888, .972, 1.111, 1.556, .743],
    "4482": [.817, 1.006, .915, 1.020, .926, 1.086, 1.295, .861, .917, 1.027, 1.428, .685],
    "44831": [.913, .831, .876, 1.059, .896, .865, .861, .861, .918, .990, 2.151, .769],
    "442": [.901, 1.017, .970, 1.017, .995, 1.022, 1.018, 1.014, .999, 1.062, 1.078, .885],
    "443": [.875, .951, .909, .968, .954, .990, .995, .958, .959, 1.145, 1.362, .917],
    "444": [.788, 1.005, 1.112, 1.134, 1.128, 1.075, 1.007, .998, 1.041, .949, .945, .789],
    "4451": [.911, .989, .977, 1.037, .985, 1.028, 1.011, .979, 1.017, .998, 1.055, 1.004],
    "4453": [.843, .926, .937, 1.045, 1.016, 1.062, .988, .958, 1.018, 1.020, 1.304, .857],
    "446": [.921, 1.014, .988, .987, 1.002, .994, .982, 1.005, 1.039, .971, 1.124, .957],
    "451": [.789, .953, .902, .988, .992, .998, 1.088, .940, .951, 1.096, 1.458, .830],
    "453": [.859, .981, .972, 1.075, 1.094, 1.047, 1.013, .993, 1.073, .952, 1.050, .861],
    "4413": [.885, 1.037, 1.031, 1.017, 1.048, 1.042, 1.041, 1.017, 1.048, .955, .969, .894]}}
CENSUS_NAME = {"722": "restaurants and bars", "448": "clothing stores", "4482": "shoe stores", "44831": "jewelry stores", "442": "furniture and home stores", "443": "electronics stores",
               "444": "hardware and garden stores", "4451": "grocery stores", "4453": "beer, wine and liquor stores", "446": "health and personal care stores", "451": "sporting goods, hobby and book stores",
               "453": "florists, gift, pet and other small stores", "4413": "auto parts and tire stores"}
CENSUS_ES = {"722": "restaurantes y bares", "448": "tiendas de ropa", "4482": "zapaterías", "44831": "joyerías", "442": "mueblerías y tiendas del hogar", "443": "tiendas de electrónica",
             "444": "ferreterías y jardinería", "4451": "supermercados", "4453": "licorerías", "446": "tiendas de salud y cuidado personal", "451": "tiendas de deportes, pasatiempos y libros",
             "453": "florerías, regalos, mascotas y otras tiendas pequeñas", "4413": "refaccionarias y llanteras"}
# A salon, a repair shop, a gym or a trade is not a store: those words are read first and get no Census factor.
NOT_COVERED = re.compile(r"(?i)salon|barber|spa\b|nail|repair|mechanic|body shop|plumb|hvac|electrician|contract|roof|clean|laundr|gym|fitness|studio|clinic|dental|vet\b|veterin|groom|tattoo|photograph|landscap|daycare|auto (service|care|detail)|peluquer|est[eé]tica|taller|limpieza")
TYPES = [("44831", r"jewel|joyer"), ("4482", r"shoe|zapat"), ("448", r"cloth|boutique|apparel|fashion|dress|ropa"), ("4453", r"liquor|wine (shop|store)|beer (shop|store)|bottle shop|licorer"),
         ("722", r"caf|coffee|restaurant|bar\b|pub\b|bakery|pizz|deli\b|diner|taquer|food truck|ice cream|juice|brewery|taproom|catering|panader|restaurante"),
         ("4413", r"auto parts|tire|llanter|refaccion"), ("442", r"furnitur|home (decor|goods)|mattress|muebl"), ("443", r"electronic|appliance|phone store"), ("444", r"hardware|garden|nursery|lumber|paint store|ferreter|vivero"),
         ("4451", r"grocer|market\b|bodega|convenience|abarrotes|carnicer|butcher"), ("446", r"pharmac|vitamin|supplement|beauty supply|cosmetic|optical|farmacia"),
         ("451", r"sport|bike shop|hobby|toy|craft|book ?(store|shop)|music store|fabric|yarn|game store|librer|juguet"), ("453", r"gift|florist|flower|pet (store|shop|supply)|stationer|thrift|vintage|antique|smoke shop|vape|art gallery|florer|regalo|mascota")]
KIND = {"en": {"payroll": "Payroll", "payroll tax": "Payroll tax", "sales tax": "Sales tax", "rent": "Rent", "loan": "Loan payment", "advance": "Cash advance", "card": "Credit card payment", "insurance": "Insurance",
               "utilities": "Utilities", "owner": "Your own draw", "supplier": "Supplier", "tax": "Tax payment", "license": "License", "other": "Bill"},
        "es": {"payroll": "Nómina", "payroll tax": "Impuesto de nómina", "sales tax": "Impuesto sobre ventas", "rent": "Renta", "loan": "Pago de préstamo", "advance": "Adelanto de efectivo", "card": "Pago de tarjeta de crédito", "insurance": "Seguro",
               "utilities": "Servicios", "owner": "Tu propio retiro", "supplier": "Proveedor", "tax": "Pago de impuestos", "license": "Licencia", "other": "Cuenta"}}
EVERY = ("weekday", "week", "2 weeks", "twice a month", "month", "quarter", "year", "once")
PERIOD = {"weekday": 1.4, "week": 7, "2 weeks": 14, "twice a month": 15.21875, "month": 30.4375, "quarter": 91.3125, "year": 365.25}
ASKABLE = ("rent", "supplier", "insurance", "utilities", "other", "license")
SBA = "https://www.sba.gov/document/sop-50-10-lender-development-company-loan-programs"


def blank(name="", typ="", state="", lang="en"):
    return {"cash_version": 1, "lang": lang, "business": {"name": name, "type": typ, "state": state}, "rough": True,
            "start": {"date": "", "balance": None, "not_cleared": 0, "all_accounts_counted": None},
            "set_aside": {"sales_tax": None, "payroll_tax": None, "tips": None}, "late": {"payroll_tax": None, "sales_tax": None}, "payroll": None, "missing_bills_asked": False,
            "sales": {"weekly": None, "cash_banked_weekly": 0, "source": "", "seen": None, "season": "", "busy_months": [], "busy_up_pct": None, "slow_months": [], "slow_down_pct": None, "days": None, "history": None},
            "everyday": {"weekly": None, "source": "", "moves_with_sales": True}, "bills": [], "money_coming": [], "owed_to_you": {"total": None, "over_30": None},
            "advance": None, "test": {"sales_down_pct": 10, "days_late": 7}}


def cents(v):
    return None if v is None or v == "" else mf.money(v if isinstance(v, str) else f"{v:.4f}")


def to_dollars(c):
    return None if c is None else round(c / 100, 2)


def code_for(typ):
    if not typ or NOT_COVERED.search(typ):
        return None
    return next((c for c, rx in TYPES if re.search(rx, typ, re.I)), None)


# ------------------------------------------------------------------------------------------------ the arithmetic
def factor_table():
    p = FOLDER / "census.json"
    if p.is_file():
        t = mf.load_json(p, "")
        if t.get("factors") and t.get("months"):
            return t
    return CENSUS


def month_days(d):
    return (date(d.year + d.month // 12, d.month % 12 + 1, 1) - date(d.year, d.month, 1)).days


def season(plan):
    """A function: how a day in that month compares with an average day (1.0), and where that comes from."""
    s = plan["sales"]
    if s.get("season") == "own" and s.get("history"):
        h = {int(k): float(v) for k, v in s["history"].items()}
        return lambda d: h.get(d.month, 1.0)
    if s.get("season") == "census":
        t, code = factor_table(), code_for(plan["business"].get("type"))
        if code:
            f = dict(zip(t["months"], t["factors"][code]))
            newest = {int(m[5:]): v for m, v in sorted(f.items())}
            # The factor is for a whole month. A day's share divides out the month's length, so February is not read as slow because it is short.
            return lambda d: f.get(f"{d:%Y-%m}", newest[d.month]) * 30.4375 / month_days(d)
    if s.get("season") == "owner":
        up, down = (s.get("busy_up_pct") or 0) / 100, (s.get("slow_down_pct") or 0) / 100
        return lambda d: 1 + up if d.month in (s.get("busy_months") or []) else 1 - down if d.month in (s.get("slow_months") or []) else 1.0
    return lambda d: 1.0


def bill_dates(b, start, end):
    every, first = b["every"], mf.day(b["next"])
    if every == "once":
        return [first] if start <= first <= end else []
    out, d, anchor = [], first, b.get("day") or first.day
    left = cents(b.get("left_to_pay"))
    while d <= end:
        if left is not None and left <= 0:
            break
        if d >= start:
            out.append(d)
            if left is not None:
                left -= cents(b["amount"])
        d = cr.step(d, every, anchor)
    return out


def events(plan, start, end, move=None):
    """[(date, cents, bill number)] for every dated bill. move: {bill number: function(date) -> date or None}."""
    out = []
    for i, b in enumerate(plan["bills"]):
        left = cents(b.get("left_to_pay"))
        for d in bill_dates(b, start, end):
            a = cents(b["amount"])
            if left is not None:
                a, left = min(a, left), left - min(a, left)
            if move and i in move:
                d = move[i](d)
            if d is not None and d <= end and a:
                out.append((d, a, i))
    return sorted(out)


def simulate(plan, down=0.0, late=0, move=None):
    """Day by day for 13 weeks, in whole cents, then added up by week. Each day is judged by where it ends."""
    start = mf.day(plan["start"]["date"])
    end = start + timedelta(days=7 * WEEKS - 1)
    rel, s = season(plan), plan["sales"]
    weekly, ev = cents(s["weekly"]) + (cents(s.get("cash_banked_weekly")) or 0), events(plan, start, end, move)
    share = s.get("days") or [1 / 7] * 7
    dep = lambda d: weekly * share[d.weekday()] * rel(d)
    every, moves = cents(plan["everyday"]["weekly"]) or 0, plan["everyday"].get("moves_with_sales", True)
    coming = [(mf.day(m["date"]) + timedelta(days=late), cents(m["amount"])) for m in plan["money_coming"]]
    sa = plan["set_aside"]
    held = {"sales tax": cents(sa.get("sales_tax")) or 0, "payroll tax": cents(sa.get("payroll_tax")) or 0}
    tips = cents(sa.get("tips")) or 0
    build = {k: sum(cents(b["amount"]) / PERIOD[b["every"]] for b in plan["bills"] if b["kind"] == k and b["every"] in PERIOD) for k in held}
    bal, days = cents(plan["start"]["balance"]) - (cents(plan["start"].get("not_cleared")) or 0), []
    opening0 = bal
    for n in range(7 * WEEKS):
        d = start + timedelta(days=n)
        inn = 0 if n < late else round(dep(d - timedelta(days=late)) * (1 - down))
        inn += sum(a for x, a in coming if x == d)
        due = [(a, i) for x, a, i in ev if x == d]
        # everyday spending falls and rises with the season, never with the low-sales test: stock is often bought before sales drop
        out = round(every / 7 * (rel(d) if moves else 1)) + sum(a for a, _ in due)
        for k in held:
            paid = sum(a for a, i in due if plan["bills"][i]["kind"] == k)
            held[k] = max(0, held[k] + round(build[k]) - paid)
        o, bal = bal, bal + inn - out
        days.append({"date": d, "open": o, "in": inn, "out": out, "close": bal, "held": sum(held.values()) + tips, "use": bal - sum(held.values()) - tips, "bills": due})
    weeks = []
    for w in range(WEEKS):
        x = days[7 * w:7 * w + 7]
        low = min(x, key=lambda y: y["use"])
        weeks.append({"start": x[0]["date"], "open": x[0]["open"], "in": sum(y["in"] for y in x), "out": sum(y["out"] for y in x), "close": x[-1]["close"], "held": x[-1]["held"],
                      "use": low["use"], "low_day": low["date"], "bank_low": min(y["close"] for y in x), "bills": [(y["date"], a, i) for y in x for a, i in y["bills"]]})
    return {"start": opening0, "use_now": opening0 - sum(cents(sa.get(k)) or 0 for k in ("sales_tax", "payroll_tax", "tips")), "days": days, "weeks": weeks}


def lowest(sim):
    return min(sim["days"], key=lambda d: d["use"])


def bill_name(b, lang):
    k = KIND[lang].get(b["kind"], KIND[lang]["other"])
    n = re.sub(r"\s+", " ", str(b.get("name") or "")).strip()
    if b["kind"] in ("supplier", "other", "license", "loan", "insurance", "utilities", "card") and n and n.lower() != b["kind"] and n.lower() != k.lower():
        return n if n != n.lower() else n.title()
    return k


def bill_label(b, lang):
    n = bill_name(b, lang)
    return n if n in KIND[lang].values() or b["kind"] in ("supplier", "other", "license") else n


def causes(plan, week, avg_in, lang):
    """The one or two largest dated bills up to the low day, and a slow sales week if it is one."""
    due = sorted(((a, i) for d, a, i in week["bills"] if d <= week["low_day"]), reverse=True)
    names = []
    for a, i in due:
        if a < 0.15 * due[0][0]:
            break
        n = bill_label(plan["bills"][i], lang)
        t = f"{n[0].lower() + n[1:] if n in KIND[lang].values() else n} ({dollars(a)})"
        if t not in names:
            names.append(t)
    slow = week["in"] < 0.92 * avg_in
    andw = " y " if lang == "es" else " and "
    t = andw.join(names[:2])
    if slow:
        t += (andw if t else "") + ("una semana de ventas bajas" if lang == "es" else "a slow sales week")
    return t or ("los gastos de todos los días" if lang == "es" else "everyday spending above sales")


def fixes(plan, sim, lang):
    """The safest first, each with its own dollars, and what they do together (run again through the same arithmetic).
    Payroll and taxes are never moved. A cash advance is never on this list."""
    es = lang == "es"
    low = lowest(sim)
    gap = -low["use"]
    if gap <= 0:
        return [], None, gap
    ds = sim["days"]
    back = next((d["date"] for d in ds if d["date"] > low["date"] and d["use"] > gap / 2), None)
    out, move = [], {}
    own, hold = 0, {}
    for d, a, i in sorted(((d, a, i) for w in sim["weeks"] for d, a, i in w["bills"] if plan["bills"][i]["kind"] == "owner" and d <= low["date"]), reverse=True):
        if own < gap:       # only as many draws as the gap needs, the latest ones first
            own += a
            hold.setdefault(i, set()).add(d)
    if own:
        since = say_date(min(d for x in hold.values() for d in x), lang)
        when = (f" hasta el {say_date(back, lang)}" if es else f" until {say_date(back)}") if back else ""
        out.append((f"Deja de tomar tu propio dinero desde el {since}{when}." if es else f"Hold your own draw from {since}{when}.", f"Así quedan {dollars(own)} en el banco antes del día más bajo." if es else f"That keeps {dollars(own)} in the bank for the low point."))
        for i, when in hold.items():
            move[i] = lambda d, w=when: None if d in w else d
    n = max(1, ((low["date"] - ds[0]["date"]).days + 1) // 7)
    ew = cents(plan["everyday"]["weekly"]) or 0
    if ew:
        out.append(("Compra menos mercancía y suministros antes de esa fecha." if es else "Buy less stock and supplies before then.",
                    f"Gastas unos {dollars(ew)} por semana. Cada $100 menos por semana suma {dollars(10000 * n)} para el {say_date(low['date'], lang)}." if es
                    else f"You spend about {dollars(ew)} a week. Every $100 a week you hold back adds {dollars(10000 * n)} by {say_date(low['date'])}."))
    owed = plan.get("owed_to_you") or {}
    if (cents(owed.get("total")) or 0) > 0:
        late = cents(owed.get("over_30")) or 0
        out.append(("Cobra lo que te deben." if es else "Collect what people owe you.", (f"Te deben {dollars(cents(owed['total']))}" + (f", {dollars(late)} con más de 30 días de atraso" if late else "") + ". Pide primero lo más antiguo, esta semana.") if es
                    else f"You are owed {dollars(cents(owed['total']))}" + (f", {dollars(late)} of it over 30 days late" if late else "") + ". Ask for the oldest first, this week."))
    first = next(x["date"] for x in ds if x["use"] < 0)       # the first short day is the one to call about now
    ask = sorted(((a, d, i) for w in sim["weeks"] for d, a, i in w["bills"] if plan["bills"][i]["kind"] in ASKABLE and first - timedelta(days=13) <= d <= first + timedelta(days=6) and a >= 20000), key=lambda x: -x[0])[:2]
    if ask:
        nm = lambda i: bill_label(plan["bills"][i], lang)
        list_ = (" y " if es else " and ").join(f"{nm(i)} ({dollars(a)}, {say_date(d, lang)})" for a, d, i in ask)
        out.append(("Pide más tiempo antes de la fecha de pago, no después." if es else "Ask for more time before the due date, not after.",
                    f"{list_}. Pide dos semanas más, por escrito." if es else f"{list_}. Ask for two more weeks, in writing."))
        hits = {}
        for a, d, i in ask:
            hits.setdefault(i, set()).add(d)
        for i, when in hits.items():
            move[i] = lambda d, w=when: d + timedelta(days=14) if d in w else d
    after = lowest(simulate(plan, move=move)) if move else low
    left = -after["use"]
    more_out = sum(w["out"] for w in sim["weeks"]) > 1.02 * sum(w["in"] for w in sim["weeks"])
    if left > 0:
        out.append(("Habla con tu banco o cooperativa de crédito ahora, antes de necesitarlo." if es else "Talk to your bank or credit union now, before you need it.",
                    f"Pregunta por una línea de crédito de unos {dollars(round_up(left))}. " + ("El crédito da tiempo, no arregla que salga más de lo que entra. " if more_out else "") + "Un asesor de SBDC te ayuda gratis a prepararte: americassbdc.org." if es
                    else f"Ask about a line of credit of about {dollars(round_up(left))}. " + ("Credit buys time. It does not fix more going out than coming in. " if more_out else "") + "An SBDC adviser helps you get ready for free: americassbdc.org."))
    return out, (after if move else None), gap


def round_up(c):
    s = 50000 if c > 200000 else 10000
    return (c + s - 1) // s * s


# ------------------------------------------------------------------------------------------------ what is missing
def problems(plan):
    """(FIX, LOOK). FIX stops the forecast. Each starts with one short label."""
    fix, look = [], []
    st, s, late = plan["start"], plan["sales"], plan["late"]
    num = lambda v: v is not None and not isinstance(v, bool) and cents(v) is not None
    if late.get("payroll_tax") is None or late.get("sales_tax") is None:
        fix.append("late-taxes: ask \"Is any payroll tax or sales tax already late?\" and write true or false for both in late")
    if not mf.day(st.get("date")):
        fix.append("start: start.date is empty. It is the day the balance is for, as YYYY-MM-DD")
    if not num(st.get("balance")):
        fix.append("balance: ask what is in the bank today, all business accounts together")
    elif st.get("all_accounts_counted") is not True:
        look.append("balance: ask whether every business account is in that number, and whether any check or payment has not cleared yet (start.not_cleared)")
    if not num(s.get("weekly")) or cents(s["weekly"]) < 0:
        fix.append("sales: ask what lands in the bank in a normal week, after card fees")
    if plan.get("payroll") not in ("yes", "none"):
        fix.append("payroll: ask \"Do you have a payroll?\" and write yes or none in payroll")
    elif plan["payroll"] == "yes" and not any(b.get("kind") == "payroll" for b in plan["bills"]):
        fix.append("payroll: there is a payroll but no payroll bill. Ask how much, how often and the next date")
    elif plan["payroll"] == "yes" and not any(b.get("kind") == "payroll tax" for b in plan["bills"]) and plan.get("payroll_tax_in_payroll") is not True:
        look.append("payroll-tax: ask whether the payroll amount already includes the payroll taxes (many payroll services take both at once). If yes, set payroll_tax_in_payroll to true. If no, add a payroll tax bill")
    for i, b in enumerate(plan["bills"]):
        t = f"bills[{i}] ({b.get('name') or b.get('kind')})"
        if b.get("kind") == "person":
            fix.append(f"paid-by-app: ask who gets the {dollars(cents(b.get('amount')))} paid every {b.get('every')} by Zelle, Venmo or Cash App. Staff: kind payroll (it is never held back). Their own draw: owner. A supplier: supplier")
        elif b.get("kind") not in KIND["en"]:
            fix.append(f"bill: {t} kind is one of: {', '.join(KIND['en'])}")
        if not num(b.get("amount")) or cents(b["amount"]) <= 0:
            fix.append(f"bill: {t} needs an amount in dollars")
        if b.get("every") not in EVERY:
            fix.append(f"bill: {t} every is one of: {', '.join(EVERY)}")
        d = mf.day(b.get("next"))
        if not d:
            fix.append(f"bill: {t} needs its next date, as YYYY-MM-DD")
        elif mf.day(st.get("date")) and d < mf.day(st["date"]):
            fix.append(f"bill: {t} has a next date that has passed. If it was paid, give the next one; if not, use the day it will be paid")
    for i, m in enumerate(plan["money_coming"]):
        if not mf.day(m.get("date")) or not num(m.get("amount")):
            fix.append(f"money-coming: money_coming[{i}] needs a date and an amount")
    if not num(plan["everyday"].get("weekly")):
        fix.append("everyday: ask what goes out in a normal week for stock, supplies and small bills (0 if it is all in the bills)")
    typ = plan["business"].get("type")
    if s.get("season") not in ("census", "owner", "own", "none"):
        fix.append(("season: this kind of shop is in the Census table, so set sales.season to census" if code_for(typ) else
                    "season: the Census has no seasonal table for this kind of shop. Ask which months are busy and which are slow, and about how much, then set sales.season to owner (or none if it is steady all year)"))
    elif s["season"] == "census" and not code_for(typ):
        fix.append(f"season: the Census table does not cover \"{typ}\". Ask for busy and slow months and set sales.season to owner")
    elif s["season"] == "owner" and (s.get("busy_months") and not s.get("busy_up_pct") or s.get("slow_months") and not s.get("slow_down_pct")):
        look.append("season: busy or slow months are named without how much. Ask \"About how much busier, a tenth, a quarter, half?\" The forecast treats them as normal until then")
    for k, w in (("sales_tax", "sales tax you have collected and not sent in"), ("payroll_tax", "payroll tax you are holding"), ("tips", "tips you owe your staff")):
        if plan["set_aside"].get(k) is None:
            look.append(f"set-aside: {w} is not known, so \"cash you can use\" may be too high. Ask, or write 0 if there is none")
    if not plan.get("missing_bills_asked"):
        look.append("bills: ask once about bills an export may miss: insurance, licenses, quarterly taxes, yearly renewals, loan payments, the owner's own draw. Then set missing_bills_asked to true")
    if not any(b.get("kind") == "rent" for b in plan["bills"]):
        look.append("rent: there is no rent or mortgage in the bills. Ask")
    if (plan.get("owed_to_you") or {}).get("total") is None:
        look.append("owed: ask whether customers owe them anything, and how much is over 30 days late. Write it in owed_to_you, 0 if nobody does")
    if plan.get("owner_draw") != "none" and not any(b.get("kind") == "owner" for b in plan["bills"]):
        look.append("owner: nothing is set for what the owner takes out. Ask. If it is nothing, set owner_draw to none")
    n = [b for b in plan["bills"] if b.get("kind") == "advance"]
    if (n or plan.get("advance")) and not (plan.get("advance") or {}).get("left_to_pay") and not any(b.get("left_to_pay") for b in n):
        look.append("advance: ask how much is left to pay on the advance (left_to_pay)")
    return fix, look


# ------------------------------------------------------------------------------------------------ the page
def scene(sim, low_case, lang, W, H, cls):
    """The picture: every day's usable cash for 13 weeks as one lit horizon, over or under the zero line."""
    es = lang == "es"
    ds, k = sim["days"], cls
    v, hard = [d["use"] for d in ds], [d["use"] for d in low_case["days"]]
    top, bot, small = max(v + [0]), min(v + hard + [0]), W < 600
    T, B = (56, 34) if not small else (50, 30)
    span = (top - bot) or 1
    y = lambda c: T + (top - c) / span * (H - T - B)
    x = lambda i: i / (len(ds) - 1) * W
    line = lambda a: "M" + "L".join(f"{x(i):.1f} {y(c):.1f}" for i, c in enumerate(a))
    z, li = y(0), v.index(min(v))
    lx, ly, neg = x(li), y(v[li]), v[li] < 0
    f = 'font-family="Inter,-apple-system,Segoe UI,system-ui,Arial,sans-serif"'
    o = [f'<svg class="{cls}" viewBox="0 0 {W} {H}" data-t="{T}" data-b="{B}" data-top="{top}" data-bot="{bot}" role="img" aria-label="{E("Efectivo que puedes usar, día por día" if es else "Cash you can use, day by day")}">'
         f'<defs><linearGradient id="g{k}" x1="0" x2="0" y1="{T}" y2="{z:.1f}" gradientUnits="userSpaceOnUse"><stop stop-color="#5ce1ff" stop-opacity=".72"/><stop offset="1" stop-color="#4a5dff" stop-opacity=".10"/></linearGradient>'
         f'<linearGradient id="r{k}" x1="0" x2="0" y1="{z:.1f}" y2="{max(z + 1, y(min(v + [0]))):.1f}" gradientUnits="userSpaceOnUse"><stop stop-color="#ff6b61" stop-opacity=".25"/><stop offset="1" stop-color="#ff4d6d" stop-opacity=".85"/></linearGradient>'
         f'<clipPath id="u{k}"><rect width="{W}" height="{z:.1f}"/></clipPath><clipPath id="d{k}"><rect y="{z:.1f}" width="{W}" height="{H - z:.1f}"/></clipPath></defs>']
    for i, d in enumerate(ds):
        if d["date"].day == 1 or i == 0:
            if i == 0 and any(q["date"].day == 1 for q in ds[1:16]):
                continue
            o.append(f'<line x1="{x(i):.1f}" x2="{x(i):.1f}" y1="{T}" y2="{H - B}" stroke="#a9bcf0" stroke-opacity=".16"/><text x="{x(i) + 6:.1f}" y="{H - 10}" {f} font-size="15" fill="#9fb0d8">{mf.MONTHS[lang][d["date"].month - 1].capitalize() if not small else mf.MONTHS[lang][d["date"].month - 1][:3].capitalize()}</text>')
    area = line(v) + f"L{W} {z:.1f}L0 {z:.1f}Z"
    o.append(f'<path class="area" clip-path="url(#u{k})" fill="url(#g{k})" d="{area}"/><path class="area" clip-path="url(#d{k})" fill="url(#r{k})" d="{area}"/>'
             f'<path d="{line(hard)}" fill="none" stroke="#fff" stroke-opacity=".42" stroke-width="1.5" stroke-dasharray="2 6" stroke-linecap="round"/>'
             f'<line x1="0" x2="{W}" y1="{z:.1f}" y2="{z:.1f}" stroke="#fff" stroke-opacity=".5"/>'
             f'<path class="edge" pathLength="1" clip-path="url(#u{k})" d="{line(v)}" fill="none" stroke="#a5f0ff" stroke-width="{3 if not small else 2.4}" stroke-linejoin="round"/><path class="edge" pathLength="1" clip-path="url(#d{k})" d="{line(v)}" fill="none" stroke="#ff8f86" stroke-width="{3 if not small else 2.4}" stroke-linejoin="round"/>')
    c = "#ff6b61" if neg else "#5ce1ff"
    end = "end" if lx > W * .72 else "start" if lx < W * .2 else "middle"
    ty = (z + 30 if z + 44 < H - B else ly + 38) if not neg else min(ly + 32, H - B - 4)
    if neg and ly + 40 > H - B:
        ty, lx2, end = ly - 2, lx + (-22 if lx > W / 2 else 22), "end" if lx > W / 2 else "start"
    else:
        lx2 = lx
    day_ = say_date(ds[li]["date"], lang, short=True)
    o.append(f'<g class="low"><circle class="glow" cx="{lx:.1f}" cy="{ly:.1f}" r="17" fill="{c}" opacity=".3"/><circle cx="{lx:.1f}" cy="{ly:.1f}" r="6.5" fill="#fff" stroke="{c}" stroke-width="3"/>'
             f'<text x="{lx2:.1f}" y="{ty:.1f}" text-anchor="{end}" {f} font-size="{25 if not small else 20}" font-weight="700" fill="#fff" stroke="#0b1020" stroke-width="5" paint-order="stroke">{dollars(v[li])}<tspan font-size="15" font-weight="500" fill="#d5dcf0"> {E(day_)}</tspan></text></g>')
    hy = max(16, min(H - B - 6, y(hard[-1]) - 9))
    o.append(f'<text x="{W - 6}" y="{y(0) - 9:.1f}" text-anchor="end" {f} font-size="14" fill="#d5dcf0" stroke="#0b1020" stroke-width="4" paint-order="stroke">{"Cero" if es else "Zero"}</text>'
             + ("" if small else f'<text x="{W - 6}" y="{hy:.1f}" text-anchor="end" {f} font-size="14" fill="#d5dcf0" stroke="#0b1020" stroke-width="4" paint-order="stroke">{E("Prueba difícil" if es else "Hard test")}</text>') + "</svg>")
    return "".join(o)


def paydays(plan, sim, low_case, lang):
    """Can they make payroll? Every payday in the forecast, checked by where that day ends, as planned and in the hard test."""
    es = lang == "es"
    pay = lambda s: [(d["date"], d["use"]) for d in s["days"] if any(plan["bills"][i]["kind"] == "payroll" for _, i in d["bills"])]
    a, b = pay(sim), pay(low_case)
    if not a:
        return ""
    miss, hard = next((d for d, u in a if u < 0), None), next((d for d, u in b if u < 0), None)
    say = lambda d: say_date(d, lang, weekday=True)
    if miss is None:
        t = f"Las {len(a)} nóminas de estas 13 semanas quedan cubiertas." if es else f"All {len(a)} paydays in these 13 weeks are covered."
    elif miss == a[0][0]:
        t = f"La primera nómina, el {say(miss)}, ya no queda cubierta." if es else f"The first payday, {say(miss)}, is already short."
    else:
        t = f"Las nóminas quedan cubiertas hasta la del {say(miss)}, la primera que no." if es else f"Paydays are covered until {say(miss)}, the first one that is not."
    if hard is None:
        t += " En la prueba difícil, también." if es and miss is None else " In the hard test, too." if miss is None else ""
    elif hard != miss:
        t += f" En la prueba difícil, la primera que no alcanza es la del {say(hard)}." if es else f" In the hard test, the first one you cannot cover is {say(hard)}."
    return t


def bill_map(plan, sim, lang):
    """Every dated bill by week: a bigger dot is a bigger bill. It shows which weeks pile up."""
    es, tot = lang == "es", {}
    for n, w in enumerate(sim["weeks"]):
        for _, a, i in w["bills"]:
            tot.setdefault(i, [0] * WEEKS)[n] += a
    rows = sorted(tot.items(), key=lambda t: -sum(t[1]))[:9]
    if not rows:
        return ""
    big = max(max(r) for _, r in rows) or 1
    red = ["bad" if w["use"] < 0 else "" for w in sim["weeks"]]
    o = [f'<section class="noprint"><h2>{"Cuándo se juntan tus cuentas" if es else "When your bills pile up"}</h2><div class="dots"><span></span>'
         + "".join(f'<span class="d {red[n]}{"" if n % 3 == 0 else " skip"}">{w["start"].month}/{w["start"].day}</span>' if not es else f'<span class="d {red[n]}{"" if n % 3 == 0 else " skip"}">{w["start"].day}/{w["start"].month}</span>' for n, w in enumerate(sim["weeks"]))]
    for i, r in rows:
        b = plan["bills"][i]
        name = bill_label(b, lang)
        o.append(f"<span>{E(name[:1].upper() + name[1:])}</span>" + "".join(f'<span class="d {red[n]}{" a" if b["kind"] == "advance" else ""}">' + (f'<i style="width:calc(min(100%,36px)*{max(.2, (a / big) ** .5):.2f});aspect-ratio:1" title="{dollars(a)}"></i>' if a else "") + "</span>" for n, a in enumerate(r)))
    x = ("Punto más grande: cuenta más grande." + (" Columna roja: semana en la que falta dinero." if any(red) else "")) if es else ("Bigger dot: bigger bill." + (" Red column: a week you run short." if any(red) else ""))
    return "".join(o) + f'</div><p class="note">{x}</p></section>'


LIVE = """
const D=%s,$=q=>document.querySelector(q),A=[...document.querySelectorAll('.stage svg:not(.p)')],s=$('#sales'),h=$('#hold');
const m=c=>(c<0?'-':'')+'$'+Math.abs(Math.round(c/100)).toLocaleString('en-US');
function go(){const p=+s.value,k=h?+h.value*100:0,v=D.use.map((c,i)=>c+D.pct[i]*p+k*(i+1)/7);
$('#so').textContent=(p>0?'+':'')+p+'%%';if(h)$('#ho').textContent=m(k);
for(const g of A){const[, ,W,H]=g.getAttribute('viewBox').split(' ').map(Number),e=g.dataset,t=+e.t,b=+e.b,u=+e.top,l=+e.bot,y=c=>t+(u-c)/((u-l)||1)*(H-t-b),n=v.length-1;
const L='M'+v.map((c,i)=>(i/n*W).toFixed(1)+' '+y(c).toFixed(1)).join('L');g.querySelectorAll('.edge').forEach(x=>{x.classList.remove('go');x.setAttribute('d',L)});
g.querySelectorAll('.area').forEach(x=>x.setAttribute('d',L+'L'+W+' '+y(0)+'L0 '+y(0)+'Z'));g.querySelector('.low').style.display=p||k?'none':''}
const w=Math.min(...v),i=v.indexOf(w),f=v.findIndex(c=>c<0);const L=$('#rl');L.textContent=m(w);L.className=w<0?'neg':'';$('#rd').textContent=D.day[i];
$('#rf').textContent=f<0?D.never:D.day[f];$('#rf').className=f<0?'':'neg'}
s.oninput=go;if(h)h.oninput=go;$('#lab').hidden=false;go();A.forEach(g=>g.querySelectorAll('.edge').forEach(x=>{x.classList.add('go');x.onanimationend=()=>x.classList.remove('go');setTimeout(()=>x.classList.remove('go'),1700)}));
"""


def live(plan, sim, lang):
    """The sliders. The page holds two lists made by simulate(): each day's cash, and what one percent of sales is worth by then."""
    es = lang == "es"
    ten = simulate(plan, .1)["days"]
    ew = (cents(plan["everyday"]["weekly"]) or 0) // 100
    data = {"use": [d["use"] for d in sim["days"]], "pct": [round((d["use"] - t["use"]) / 10, 2) for d, t in zip(sim["days"], ten)],
            "day": [say_date(d["date"], lang, weekday=True) for d in sim["days"]], "never": "Nunca" if es else "Never"}
    top = max(50, round(ew * .5 / 50) * 50) if ew >= 100 else 0
    hold = (f'<label for="hold">{"Compra menos cada semana" if es else "Buy less each week"} <b id="ho"></b><input type="range" id="hold" min="0" max="{top}" step="{max(10, round(top / 50 / 10) * 10)}" value="0"></label>') if top else ""
    h = (f'<div class="lab noprint" id="lab" hidden><h2>{"Prueba un cambio" if es else "Try a change"}</h2><p>{"Mueve un control y mira cómo responde tu efectivo." if es else "Move a slider and watch your cash respond."}</p><div class="dials">'
         f'<label for="sales">{"Ventas" if es else "Sales"} <b id="so"></b><input type="range" id="sales" min="-20" max="20" step="1" value="0"></label>{hold}</div>'
         f'<div class="res" aria-live="polite"><div><span>{"Tu día más bajo sería" if es else "Your lowest day would be"}</span><b id="rl"></b><span id="rd"></span></div><div><span>{"Primer día sin dinero" if es else "First day you run short"}</span><b id="rf"></b></div></div></div>')
    return h, LIVE % json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def advance_blame(plan, sim, avg_in, avg_out, lang):
    """How much of the gap is the cash advance: the same forecast run again without its payments. "" with no advance."""
    es = lang == "es"
    n = {i for i, b in enumerate(plan["bills"]) if b["kind"] == "advance"}
    tot = sum(a for w in sim["weeks"] for _, a, i in w["bills"] if i in n)
    if not tot:
        return ""
    wk = dollars(round(sum(a for _, a, i in sim["weeks"][0]["bills"] if i in n)) or round(tot / WEEKS))
    low = lowest(simulate({**plan, "bills": [b for b in plan["bills"] if b["kind"] != "advance"]}))
    if low["use"] >= 0:
        s = (f"La causa principal es tu adelanto de efectivo: se lleva unos {wk} por semana. Sin esos pagos, no te faltaría dinero en estas 13 semanas." if es
             else f"The main cause is your cash advance: it takes about {wk} a week. Without those payments, you would not run short in these 13 weeks.")
        return s
    s = f"Tu adelanto de efectivo es parte de la causa: se lleva unos {wk} por semana." if es else f"Your cash advance is part of the cause: it takes about {wk} a week."
    rest = avg_out - tot / WEEKS
    if rest <= avg_in < avg_out:
        return s + (" Sin él, entraría más de lo que sale." if es else " Without it, more would come in than goes out.")
    return s + (f" Aun sin él, faltarían {dollars(-low['use'])} el {say_date(low['date'], lang)}." if es else f" Even without it, you would be {dollars(-low['use'])} short on {say_date(low['date'])}.")


def headline(plan, sim, lang):
    es = lang == "es"
    low = lowest(sim)
    wk = next(w for w in sim["weeks"] if w["start"] <= low["date"] <= w["start"] + timedelta(days=6))
    avg_in = sum(w["in"] for w in sim["weeks"]) / WEEKS
    avg_out = sum(w["out"] for w in sim["weeks"]) / WEEKS
    when = say_date(low["date"], lang, weekday=True)
    first = next((d for d in sim["days"] if d["use"] < 0), None)
    n = sum(1 for w in sim["weeks"] if w["use"] < 0)
    why = causes(plan, wk, avg_in, lang)
    if first:
        bank = next((d for d in sim["days"] if d["close"] < 0), None)
        fd = say_date(first["date"], lang, weekday=True)
        if bank:
            h = f"Te faltaría dinero a partir del {fd}." if es else f"You would run short starting {fd}."
        else:
            h = f"Desde el {fd} estarías usando dinero que no es tuyo." if es else f"Starting {fd}, you would be spending money that is not yours."
        blame = advance_blame(plan, sim, avg_in, avg_out, lang)
        p = f"El peor día es el {when}: faltan {dollars(-low['use'])}. " if es else f"The worst day is {when}: {dollars(-low['use'])} short. "
        p += blame or (f"Qué lo causa: {why}." if es else f"What causes it: {why}.")
        if not bank:
            p += " Lo que falta saldría de los impuestos y propinas que guardas para otros." if es else " The gap would come out of the taxes and tips you are holding for others."
        if n > 1:
            p += f" {n} de las 13 semanas quedan en rojo." if es else f" {n} of the 13 weeks are short."
        if not blame and avg_out - avg_in > 0.02 * avg_in:
            p += (f" Y no es solo cuestión de fechas: en promedio salen {dollars(avg_out)} por semana y entran {dollars(avg_in)}." if es else f" This is more than timing: on average {dollars(avg_out)} goes out each week and {dollars(avg_in)} comes in.")
        return "bad", h, p
    if low["use"] < avg_out:
        h = "Alcanza, pero va muy justo." if es else "You make it, but it gets tight."
        p = (f"El día más bajo es el {when}: te quedan {dollars(low['use'])} para usar, menos de una semana de gastos. Qué lo causa: {why}." if es
             else f"The lowest day is {when}, with {dollars(low['use'])} you can use. That is less than one week of spending. What causes it: {why}.")
        return "warn", h, p
    h = "No te quedas sin efectivo en las próximas 13 semanas." if es else "You do not run out of cash in the next 13 weeks."
    return "ok", h, (f"El día más bajo es el {when}, con {dollars(low['use'])} que puedes usar." if es else f"The lowest day is {when}, with {dollars(low['use'])} you can use.")


def build_page(plan, sim, low_case, last=None):
    lang = "es" if plan.get("lang") == "es" else "en"
    es, t = lang == "es", plan["test"]
    tone, h, p = headline(plan, sim, lang)
    name = plan["business"].get("name") or ("Tu negocio" if es else "Your shop")
    today = mf.day(plan["start"]["date"])
    lo2, use_low = lowest(low_case), lowest(sim)
    known = all(plan["set_aside"].get(k) is not None for k in ("sales_tax", "payroll_tax", "tips"))
    o = [f'<header class="hero {tone}"><div class="in"><div class="top"><span><b>{E(name)}</b> · {"Revisión de efectivo" if es else "Cash Check"}</span><span>{say_date(today, lang, year=True)} {"a" if es else "to"} {say_date(sim["days"][-1]["date"], lang, year=True)}</span></div>']
    if plan.get("rough", True):
        o.append(f'<div class="rough">{"Cálculo aproximado, hecho con tus respuestas y no con tus registros" if es else "Rough estimate, from your answers and not your records"}</div>')
    o.append(f'<div class="answer {tone}"><h1>{E(h)}</h1><p>{E(p)}</p></div></div><figure class="stage">{scene(sim, low_case, lang, 1120, 400, "w")}{scene(sim, low_case, lang, 390, 330, "n")}{scene(sim, low_case, lang, 1120, 235, "p")}</figure><div class="in">')
    aside = sim["start"] - sim["use_now"]
    names = {"sales_tax": ("sales tax", "impuesto sobre ventas"), "payroll_tax": ("payroll tax", "impuesto de nómina"), "tips": ("tips", "propinas")}
    join = lambda x: (" y " if es else " and ").join([", ".join(x[:-1]), x[-1]] if len(x) > 1 else x)
    held = [w[es] for k, w in names.items() if cents(plan["set_aside"].get(k))]
    lost = [w[es] for k, w in names.items() if plan["set_aside"].get(k) is None]
    note1 = f"{dollars(sim['start'])} en el banco" if es else f"{dollars(sim['start'])} in the bank"
    if aside:
        note1 += f", menos {dollars(aside)} que guardas ({join(held)})" if es else f", minus {dollars(aside)} you hold for others ({join(held)})"
    if lost:
        note1 += f". Falta saber cuánto guardas de {join(lost)}" if es else f". Not known yet: the {join(lost)} you hold"
    pct = f"{t['sales_down_pct']:g}"
    o.append('<p class="key">' + (f"Efectivo que puedes usar cada día. Línea de puntos: la prueba difícil, con ventas {pct}% más bajas y una semana tarde." if es else f"Cash you can use, every day. Dotted line: the hard test, with sales down {pct}% and a week late.") + "</p>")
    neg = lambda c: ' class="neg"' if c < 0 else ""
    o.append('<div class="figs">'
             f'<div class="fig"><span>{"Efectivo que puedes usar hoy" if es else "Cash you can use today"}</span><b>{dollars(sim["use_now"])}</b><span>{E(note1)}</span></div>'
             f'<div class="fig"><span>{"Día más bajo" if es else "Lowest day"}</span><b{neg(use_low["use"])}>{dollars(use_low["use"])}</b><span>{E(say_date(use_low["date"], lang, weekday=True))}</span></div>'
             f'<div class="fig"><span>{f"Si las ventas bajan {pct}% y llegan una semana tarde" if es else f"If sales drop {pct}% and land a week late"}</span><b{neg(lo2["use"])}>{dollars(lo2["use"])}</b><span>{E(say_date(lo2["date"], lang, weekday=True))}</span></div></div></div></header><main class="in">')
    due = paydays(plan, sim, low_case, lang)
    if due:
        o.append(f'<p class="sum"><b>{"¿Alcanza para la nómina?" if es else "Can you make payroll?"}</b> {E(due)}</p>')
    lab, script = live(plan, sim, lang)
    o.append(lab)
    if last:
        o.append(last_block(last, lang))
    todo, after, gap = fixes(plan, sim, lang)
    if todo:
        o.append(f'<h2>{"Haz esto primero, en este orden" if es else "Do this first, in this order"}</h2><ol class="do">' + "".join(f"<li><b>{E(a)}</b>{E(b)}</li>" for a, b in todo) + "</ol>")
        if after and after["use"] > lowest(sim)["use"]:
            left = after["use"]
            d = say_date(after["date"], lang)
            held_back = any(a.startswith(("Hold", "Deja")) for a, _ in todo)
            asked = any(a.startswith(("Ask for", "Pide")) for a, _ in todo)
            what = " y ".join(x for x in ("tu retiro en espera" if held_back else "", "más tiempo en esas cuentas" if asked else "") if x) if es else " and ".join(x for x in ("your draw on hold" if held_back else "", "more time on those bills" if asked else "") if x)
            what = f"Solo con {what}" if es else f"With only {what}"
            if left >= 0:
                x = f"{what}, el día más bajo queda en {dollars(left)} ({d})." if es else f"{what}, your lowest day becomes {dollars(left)} ({d})."
            else:
                x = f"{what}, todavía faltan {dollars(-left)} el {d}." if es else f"{what}, you are still {dollars(-left)} short on {d}."
            o.append(f'<p class="sum"><b>{E(x)}</b> {"Paga siempre la nómina y los impuestos a tiempo." if es else "Keep payroll, payroll tax and sales tax on their dates."}</p>')
        else:
            o.append(f'<p class="note">{"Paga siempre la nómina y los impuestos a tiempo." if es else "Keep payroll, payroll tax and sales tax on their dates."}</p>')
    else:
        again = say_date(today + timedelta(days=28), lang)
        do = []
        if plan["set_aside"].get("sales_tax") is None or plan["set_aside"].get("payroll_tax") is None:
            do.append(("Averigua cuánto impuesto estás guardando.", "Resta ese dinero de lo que puedes usar.") if es else ("Find out how much tax you are holding.", "Take it off the cash you can use."))
        if plan.get("payroll") == "yes" and not plan.get("payroll_tax_in_payroll") and not any(b["kind"] == "payroll tax" for b in plan["bills"]):
            do.append(("Pregunta si tu nómina ya incluye los impuestos de nómina.", "Si no, falta contar esa cuenta y este resultado se ve mejor de lo que es.") if es else ("Ask whether your payroll amount includes the payroll taxes.", "If it does not, that bill is missing here and this looks better than it is."))
        if lo2["use"] < 0:
            do.append((f"Guarda un colchón antes del {say_date(lo2['date'], lang)}.", f"En la prueba difícil faltarían {dollars(-lo2['use'])}. Empieza por tomar menos para ti y esperar con las compras grandes.") if es
                      else (f"Build a cushion before {say_date(lo2['date'])}.", f"In the hard test you would be {dollars(-lo2['use'])} short. Start by taking less out for yourself and waiting on big purchases."))
        do.append((f"Repite esta revisión el {again}.", "Verás qué salió distinto a lo que esperabas.") if es else (f"Run this again on {again}.", "You will see what came out different from the forecast."))
        o.append(f'<h2>{"Haz esto" if es else "What to do"}</h2><ol class="do">' + "".join(f"<li><b>{E(a)}</b>{E(b)}</li>" for a, b in do) + "</ol>")
    adv = advance_block(plan, sim, lang)
    if adv:
        o.append(adv)
    o.append(bill_map(plan, sim, lang))
    o.append(f'<h2>{"Semana por semana" if es else "Week by week"}</h2>')
    heads = (("Semana del", "Al inicio", "Entra", "Sale", "Al final", "Lo más bajo que puedes usar") if es else ("Week of", "Start", "In", "Out", "End", "Lowest you can use"))
    o.append('<table><tr>' + "".join(f'<th{" class=wide" if i == 1 else ""}>{x}</th>' for i, x in enumerate(heads)) + "</tr>")
    for w in sim["weeks"]:
        c = "bad" if w["use"] < 0 else ""
        o.append(f'<tr class="{c}"><td>{E(say_date(w["start"], lang, short=True))}</td><td class="wide">{dollars(w["open"])}</td><td>{dollars(w["in"])}</td><td>{dollars(w["out"])}</td><td>{dollars(w["close"])}</td><td>{dollars(w["use"])}</td></tr>')
    o.append("</table>")
    o.append(f'<h2>{"Con qué se calculó" if es else "What this is built on"}</h2><ul class="plain">' + "".join(f"<li>{E(x)}</li>" for x in basis(plan, lang)) + "</ul>")
    o.append(f'<footer>{"Un pronóstico no es una promesa. No es consejo fiscal, legal ni de préstamos: para eso, habla con tu contador, abogado o asesor de SBDC. Redondeado al dólar. Hecho con AI Momentum Studio." if es else "A forecast, not a promise. Not tax, legal or lending advice: ask your CPA, attorney or SBDC adviser. Rounded to the dollar. Made with AI Momentum Studio."}</footer></main>')
    return mf.money_page(("Revisión de efectivo: " if es else "Cash Check: ") + name, "".join(o), lang, script)


def basis(plan, lang):
    es, s, out = lang == "es", plan["sales"], []
    yours = ("de tus registros" if es else "from your export") if s.get("source") == "export" else ("lo que nos dijiste" if es else "what you told us")
    x = f"Ventas que llegan al banco en una semana promedio: {dollars(cents(s['weekly']))} ({yours}" if es else f"Sales reaching the bank in an average week: {dollars(cents(s['weekly']))} ({yours}"
    if s.get("seen"):
        x += f", {s['seen']}"
    out.append(x + ").")
    if cents(s.get("cash_banked_weekly")):
        out.append(f"Más {dollars(cents(s['cash_banked_weekly']))} por semana en efectivo que depositas." if es else f"Plus {dollars(cents(s['cash_banked_weekly']))} a week in cash you deposit.")
    code = code_for(plan["business"].get("type"))
    if s.get("season") == "census" and code:
        t = factor_table()
        out.append(f"Temporada: patrón nacional de {CENSUS_ES[code]} de la Oficina del Censo de EE. UU., revisado el 16 de diciembre de 2026. Incluye cadenas; tu tienda puede ser distinta." if es and t is CENSUS else
                   f"Temporada: patrón nacional de {CENSUS_ES[code]} de la Oficina del Censo de EE. UU. ({t['revised']}). Incluye cadenas; tu tienda puede ser distinta." if es else
                   f"Season: the national pattern for {CENSUS_NAME[code]} from the U.S. Census Bureau, revised {t['revised']}. It includes chains; your shop may differ.")
    elif s.get("season") == "own":
        out.append("Temporada: tu propio patrón del último año." if es else "Season: your own pattern from the last year.")
    elif s.get("season") == "owner":
        mn = lambda ms: ", ".join(mf.MONTHS[lang][m - 1] for m in ms) or ("ninguno" if es else "none")
        out.append(f"Temporada, según tú: fuertes {mn(s['busy_months'])} (+{s.get('busy_up_pct') or 0:g}%); flojos {mn(s['slow_months'])} (-{s.get('slow_down_pct') or 0:g}%)." if es
                   else f"Season, in your words: busy {mn(s['busy_months'])} (+{s.get('busy_up_pct') or 0:g}%); slow {mn(s['slow_months'])} (-{s.get('slow_down_pct') or 0:g}%).")
    ew = cents(plan["everyday"]["weekly"]) or 0
    out.append(f"Gastos de todos los días: {dollars(ew)} por semana." if es else f"Everyday spending: {dollars(ew)} a week.")
    names = {"weekday": ("each weekday", "cada día hábil"), "week": ("a week", "por semana"), "2 weeks": ("every 2 weeks", "cada 2 semanas"), "twice a month": ("twice a month", "dos veces al mes"), "month": ("a month", "al mes"),
             "quarter": ("a quarter", "por trimestre"), "year": ("a year", "al año"), "once": ("once", "una vez")}
    out.append(("Cuentas incluidas: " if es else "Bills included: ") + "; ".join(f"{bill_label(b, lang)} {dollars(cents(b['amount']))} {names[b['every']][es]}" for b in plan["bills"]) + ".")
    if any(b["kind"] == "card" for b in plan["bills"]):
        out.append("Las compras con tarjeta se cuentan una vez, cuando pagas la tarjeta." if es else "Card purchases are counted once, when the card is paid.")
    if plan.get("payroll") == "none":
        out.append("Sin nómina: así lo dijiste." if es else "No payroll: you told us there is none.")
    return out


def advance_block(plan, sim, lang):
    es = lang == "es"
    a = plan.get("advance") or {}
    b = next((x for x in plan["bills"] if x["kind"] == "advance"), None)
    if not a and not b:
        return ""
    if b:
        i = plan["bills"].index(b)
        tot = sum(x[1] for w in sim["weeks"] for x in w["bills"] if x[2] == i)
        wk = round(sum(x[1] for x in sim["weeks"][0]["bills"] if x[2] == i)) or round(tot / WEEKS)
    else:
        q = (a.get("withheld_pct") or 0) / 100
        tot = round(sum(w["in"] for w in sim["weeks"]) * q / (1 - q)) if 0 < q < 1 else 0
        wk = round(tot / WEEKS)
    left = cents(a.get("left_to_pay") if a.get("left_to_pay") is not None else (b or {}).get("left_to_pay"))
    span = "" if left is not None and tot >= left else (f", {dollars(tot)} en estas 13 semanas" if es else f", {dollars(tot)} over these 13 weeks")
    x = [(f"Se lleva unos {dollars(wk)} por semana{span}." if es else f"It takes about {dollars(wk)} a week{span}.") if tot else ("Falta saber cuánto se lleva por semana." if es else "How much it takes each week is not known yet.")]
    if left is not None:
        x.append(f"Quedan por pagar {dollars(left)}." if es else f"{dollars(left)} is left to pay.")
        done = [d for w in sim["weeks"] for d, _, i in w["bills"] if b and i == plan["bills"].index(b)]
        if b and done and tot >= left:
            x.append(f"A este ritmo terminas de pagarlo el {say_date(done[-1], lang)}." if es else f"At this pace it is paid off on {say_date(done[-1])}.")
    if not b:
        x.append("Ya se descuenta antes de que tus ventas lleguen al banco." if es else "It is already taken out before your sales reach the bank.")
    x.append("No tomes otro adelanto para tapar este hueco: primero habla con un asesor de SBDC (gratis). Un préstamo de la SBA no puede pagar un adelanto que sigue activo (regla de la SBA vigente desde el 1 de octubre de 2026)." if es else
             "Do not take another advance to cover a gap: talk to an SBDC adviser first (free). An SBA loan cannot pay off an advance that is still active (SBA rule in effect October 1, 2026).")
    return f'<h2>{"Tu adelanto de efectivo" if es else "Your cash advance"}</h2><p class="sum">{E(" ".join(x))}</p>'


def last_block(l, lang):
    es = lang == "es"
    d = l["difference"]
    end = mf.day(l["to"])
    h = "La última vez: pronóstico y realidad" if es else "Last time: forecast and what happened"
    t = (f"Para el {say_date(end, lang)} esperabas {dollars(l['forecast_close'])} en el banco. Tenías {dollars(l['actual_close'])}: {dollars(abs(d))} {'más' if d >= 0 else 'menos'}." if es
         else f"By {say_date(end)} the forecast said {dollars(l['forecast_close'])} in the bank. You had {dollars(l['actual_close'])}: {dollars(abs(d))} {'more' if d >= 0 else 'less'}.")
    li = "".join(f"<li>{E(m['es'] if es else m['en'])}</li>" for m in l.get("misses", [])[:4])
    return f'<h2>{h}</h2><p class="sum">{E(t)}</p>' + (f'<ul class="plain">{li}</ul>' if li else "")


def stop_page(plan):
    lang = "es" if plan.get("lang") == "es" else "en"
    es, l = lang == "es", plan["late"]
    what = [w for k, w in (("payroll_tax", "impuesto de nómina" if es else "payroll tax"), ("sales_tax", "impuesto sobre ventas" if es else "sales tax")) if l.get(k)]
    w = (" y " if es else " and ").join(what)
    name = plan["business"].get("name") or ("Tu negocio" if es else "Your shop")
    if es:
        h, p = f"Alto. Primero resuelve el {w} atrasado.", "Habla con un contador (CPA) o con la agencia antes de pagar otras cuentas. Este dinero se guarda para el gobierno, y pagar a otros primero puede hacerte responsable a ti, en persona."
        do = [("Llama a un contador esta semana.", "Pregunta: ¿qué debo exactamente, qué pago primero y pedimos un plan de pagos?")]
        if l.get("payroll_tax"):
            do.append(("Impuesto de nómina: el IRS y tu estado.", "irs.gov/paymentplan explica los planes de pago. El IRS dice que usar el dinero disponible para pagar a otros acreedores cuando no puedes pagar estos impuestos es una señal de incumplimiento intencional."))
        if l.get("sales_tax"):
            do.append(("Impuesto sobre ventas: la agencia de impuestos de tu estado.", "Llama antes de que te llamen. Pregunta por un plan de pagos."))
        do.append(("Lleva esto a la reunión.", "Los avisos que recibiste, los períodos sin pagar, el saldo de hoy, tu nómina y una lista de cuentas que vencen este mes."))
        foot = "No es consejo fiscal ni legal. Cuando tengas un plan con ellos, haz tu revisión de efectivo con esos pagos incluidos."
    else:
        h, p = f"Stop here first: your {w} is late.", "Talk to a CPA or the agency before you pay other bills. This money is held for the government, and paying others first can make you personally responsible for it."
        do = [("Call a CPA this week.", "Ask: what exactly do I owe, what do I pay first, and should we ask for a payment plan?")]
        if l.get("payroll_tax"):
            do.append(("Payroll tax: the IRS and your state.", "irs.gov/paymentplan explains payment plans. The IRS says that using available money to pay other creditors when you cannot pay these taxes is a sign of willfulness."))
        if l.get("sales_tax"):
            do.append(("Sales tax: your state's tax agency.", "Call them before they call you. Ask about a payment plan."))
        do.append(("Bring this with you.", "The notices you received, which periods are unpaid, today's bank balance, your payroll, and a list of bills due this month."))
        foot = "Not tax or legal advice. Once you have a plan with them, run your Cash Check again with those payments in it."
    b = cents(plan["start"].get("balance"))
    body = (f'<header class="hero bad"><div class="in"><div class="top"><span><b>{E(name)}</b> · {"Revisión de efectivo" if es else "Cash Check"}</span><span>{say_date(mf.day(plan["start"]["date"]) or date.today(), lang, year=True)}</span></div>'
            f'<div class="answer bad"><h1>{E(h)}</h1><p>{E(p)}</p></div><p class="key"></p></div></header><main class="in">' + (f'<p class="sum">{"En el banco hoy" if es else "In the bank today"}: <b>{dollars(b)}</b></p>' if b is not None else "")
            + f'<h2>{"Qué hacer" if es else "What to do"}</h2><ol class="do">' + "".join(f"<li><b>{E(a)}</b>{E(c)}</li>" for a, c in do) + f"</ol><footer>{E(foot)}</footer></main>")
    return mf.money_page(h, body, lang)


# ------------------------------------------------------------------------------------------------ commands
def plan_path():
    return FOLDER / "cash.json"


def load_plan():
    p = mf.load_json(plan_path(), "Start with: cash_check.py new --name \"Shop name\" --type cafe")
    b = blank()
    for k, v in b.items():
        if k not in p:
            p[k] = v
        elif isinstance(v, dict) and isinstance(p[k], dict):
            for kk, vv in v.items():
                p[k].setdefault(kk, vv)
    return p


def cmd_new(a):
    if plan_path().exists() and not a.again:
        sys.exit(f"{plan_path()} is already there. Open it and change it, or add --again to start over (the old one is kept as cash-before.json).")
    if plan_path().exists():
        plan_path().replace(FOLDER / "cash-before.json")
    FOLDER.mkdir(exist_ok=True)
    (FOLDER / ".gitignore").write_text("*\n", encoding="utf-8")
    p = blank(a.name, a.type, (a.state or "").upper(), a.lang)
    if code_for(a.type):
        p["sales"]["season"] = "census"
    p["start"]["date"] = (mf.day(a.today) if a.today else date.today()).isoformat()
    mf.save_json(plan_path(), p)
    print(f"Started {plan_path()}. Nothing in it is assumed.")
    if p["sales"]["season"]:
        c = code_for(a.type)
        print(f"Season: the Census pattern for {CENSUS_NAME[c]} (revised {factor_table()['revised']}).")
    else:
        print("Season: no Census table for this kind of shop. Ask the owner for busy and slow months.")
    print("NEXT: cash_check.py read FILE ... with an export, or fill in the answers and run cash_check.py check")


def names_arg(v):
    return tuple(Path(x).name for x in v or ())


def do_read(a):
    saved_p = FOLDER / "columns.json"
    saved = mf.load_json(saved_p, "") if saved_p.is_file() else {}
    columns = {}
    for c in a.columns or ():
        n, _, spec = c.rpartition(":")
        try:
            columns[Path(n).name] = {k.strip(): int(v) for k, v in (x.split("=") for x in spec.split(","))}
        except ValueError:
            sys.exit("--columns is NAME:date=0,desc=1,amount=2 (columns are counted from 0; use out= and in= for two money columns)")
    res, say, wait = cr.read(a.files, saved, a.yes, names_arg(a.flip), names_arg(a.card), names_arg(a.bank), columns, [cr.one_time_arg(x) for x in a.one_time or ()])
    FOLDER.mkdir(exist_ok=True)
    if saved:
        mf.save_json(saved_p, saved)
    return res, say, wait


def cmd_read(a):
    plan = load_plan()
    res, say, wait = do_read(a)
    print("\n".join(say))
    if wait:
        print(f"\nNEXT: show the owner the lines above, then run read again with --yes. Nothing was saved from {', '.join(wait)}.")
        sys.exit(3)
    if not res.get("sales_rows") and not res.get("bills") and not any(res[k] for k in ("ar", "ap", "pnl")):
        sys.exit(1 if any(x.startswith("FIX") for x in say) else 0)
    s, asks = plan["sales"], []
    lang_en = "en"
    if res.get("sales_rows"):
        first, last, weeks = res["sales_from"], res["sales_to"], res["weeks"]
        span = (last - first).days + 1
        if span >= 364 and res.get("banks"):
            h = own_history(res["sales_rows"], first, last)
            if h:
                s["season"], s["history"] = "own", h
        elif s.get("season") == "" and code_for(plan["business"].get("type")):
            s["season"] = "census"
        rel = season(plan)
        total = sum(x[1] for x in res["sales_rows"])
        s["weekly"] = to_dollars(round(total / sum(rel(first + timedelta(days=n)) for n in range(span)) * 7))
        s["source"], plan["rough"] = "export", weeks < 4
        s["seen"] = f"{say_date(first, short=True)} to {say_date(last, short=True)}, {weeks} weeks" if plan.get("lang") != "es" else f"{say_date(first, 'es', short=True)} a {say_date(last, 'es', short=True)}, {weeks} semanas"
        by = [0] * 7
        for d, c in res["sales_rows"]:
            by[d.weekday()] += c
        s["days"] = [round(x / total, 6) for x in by] if weeks >= 4 and total > 0 and min(by) >= 0 else None
        print(f"\nSales reaching the bank: {dollars(total)} over {weeks} weeks, {dollars(round(total / weeks))} a week as seen, {dollars(cents(s['weekly']))} in an average week once the season is taken out.")
        if weeks < 4:
            print("LOOK history: under four weeks of history, so the page is marked rough.")
    if res.get("banks"):
        plan["everyday"].update(weekly=to_dollars(res["everyday"]), source="export")
        kept = [b for b in plan["bills"] if b.get("source") != "export"]
        new = [{"name": b["name"], "kind": b["kind"] if b["kind"] != "other" else "supplier", "amount": to_dollars(b["amount"]), "every": b["every"], "next": b["next"].isoformat(), "source": "export"} for b in res["bills"]
               if not any(k.get("kind") == b["kind"] and k.get("kind") != "supplier" and k.get("name", "").lower() == b["name"] for k in kept)]
        plan["bills"] = kept + new
        print("\nRegular bills found (read them back to the owner in plain words):")
        for b in res["bills"]:
            print(f"- {b['name']} ({b['kind']}): {dollars(b['amount'])} every {b['every']}, next {b['next']}, seen {b['seen']} times" + (", the amount varies" if b["varies"] else ""))
        print(f"Everyday spending outside those: {dollars(res['everyday'])} a week.")
        plan["start"]["date"] = (res["last"] + timedelta(days=1)).isoformat()
        old = (date.today() - res["last"]).days
        if old > 7:
            print(f"LOOK old-file: the file ends {old} days ago. A newer download gives a better page. Without one, set start.date to today and start.balance to today's balance.")
        if res["balance"] is not None:
            plan["start"].update(balance=to_dollars(res["balance"]))
            asks.append(f"The export ends {say_date(res['last'])} with {dollars(res['balance'])}. Is that every business account? Any check or payment not out yet?")
        else:
            asks.append((f"{res['no_balance'][:1].upper()}{res['no_balance'][1:]}. " if res.get("no_balance") else "") + f"What was in the bank at the end of {say_date(res['last'])}, all business accounts together?")
        if any(b["kind"] == "payroll" for b in plan["bills"]):
            plan["payroll"] = "yes"
        else:
            asks.append("I see no payroll in this export. Do you pay staff another way, or is there none?")
            print("LOOK payroll: none was found. The forecast waits until the owner says how much and when, or that there is none.")
        for b in res["bills"]:
            if b["kind"] == "person":
                asks.append(f"About {dollars(b['amount'])} goes out every {b['every']} by Zelle, Venmo or Cash App. Is that staff, a supplier, or you?")
            if b["kind"] == "advance":
                asks.append(f"{dollars(b['amount'])} goes out every {b['every']} to {b['name']}. Is that a cash advance? How much is left to pay?")
        if res["once"]:
            print("Seen but with no steady rhythm (ask when the next one is due, then add it as a bill):")
            for b in res["once"]:
                print(f"- {b['name']} ({b['kind']}): {dollars(b['amount'])} on {b['date']}, {b['why']}")
            asks.append("When is the next one due, and how much? " + "; ".join(f"{b['kind']} ({dollars(b['amount'])} on {say_date(b['date'])})" for b in res["once"][:4]) + ". Until you add them as bills they are not in the forecast.")
        if res["big"]:
            asks.append("Was this a one-time purchase? " + "; ".join(f"{dollars(a)} on {say_date(d)} ({t})" for d, a, t in res["big"][:3]) + ". If yes, run read again with " + " ".join(f"--one-time {d}:{a / 100:.2f}" for d, a, _ in res["big"][:3]))
        if res["odd_in"]:
            print("Money in that does not look like sales, so it is not counted as sales:")
            for d, a, t in res["odd_in"][:8]:
                print(f"- {dollars(a)} on {say_date(d)} ({t})")
            if sum(a for _, a, _ in res["odd_in"]) > 10000:
                asks.append("Is any of that regular sales money? (Loans, owner money and refunds are not.)")
    sq = res.get("square")
    if sq:
        wk = max(1, ((max(sq["days"]) - min(sq["days"])).days + 1) / 7)
        if sq["tax"] > 0:
            print(f"Sales tax collected through Square: about {dollars(round(sq['tax'] / wk))} a week. It belongs to the state. Ask when the last return was paid; what was collected since then goes in set_aside.sales_tax.")
            by = {}
            for d, c in sq["tax_by_day"].items():
                by[f"{d:%Y-%m}"] = by.get(f"{d:%Y-%m}", 0) + c
            print("  By month: " + ", ".join(f"{m} {dollars(c)}" for m, c in sorted(by.items())))
        if sq["waiting"] > 0 and not res.get("banks"):
            print(f"LOOK square: {dollars(sq['waiting'])} of sales had not been sent to the bank when this was exported. They arrive in the first days of the forecast and are part of the weekly average.")
        if sq["cash"] > 0:
            print(f"LOOK cash-sales: {dollars(sq['cash'])} was taken in cash ({dollars(round(sq['cash'] / wk))} a week). Square does not send that to the bank. Ask how much of it goes to the bank in a normal week and write that in sales.cash_banked_weekly.")
        if not res.get("banks"):
            plan["start"]["date"] = plan["start"]["date"] or (res["last"] + timedelta(days=1)).isoformat()
            print("Square shows money coming in, not bills. Ask for the balance, payroll, rent and other bills, everyday spending and taxes held.")
        else:
            print("Square sales and bank deposits are the same money. Sales come from the bank; Square was used for the tax, tips and fees.")
    if res.get("ar"):
        plan["owed_to_you"] = {"total": to_dollars(res["ar"]["total"]), "over_30": to_dollars(res["ar"]["over_30"])}
    if res.get("ap") and res["ap"]["total"]:
        asks.append(f"You owe vendors {dollars(res['ap']['total'])}. Which ones are due in the next few weeks, and when?")
    if res.get("pnl"):
        have = " ".join(b["name"] + " " + b["kind"] for b in plan["bills"]).lower()
        miss = [l for l in res["pnl"]["lines"] if l["section"] == "expenses" and l["month"] > 5000 and not any(w in have for w in re.findall(r"[a-z]{4,}", l["name"].lower()))]
        if miss:
            asks.append("QuickBooks also shows these costs, which are not in the bills yet: " + "; ".join(f"{l['name']} about {dollars(l['month'])} a month" for l in sorted(miss, key=lambda l: -l["month"])[:6]) + ". Which are paid from this account, and when?")
    mf.save_json(plan_path(), plan)
    print(f"\nSaved to {plan_path()}: weekly numbers and bills only, no transactions.")
    if asks:
        print("ASK the owner, one at a time:")
        for n, q in enumerate(asks, 1):
            print(f"  {n}. {q}")
    print("NEXT: write the answers into CashCheck/cash.json, then cash_check.py check")


def own_history(rows, first, last):
    """{month: how a day in that month compares with the year's average day} from a full year of the shop's own sales."""
    start = last - timedelta(days=363)
    tot, n = {}, {}
    for i in range(364):
        d = start + timedelta(days=i)
        n[d.month] = n.get(d.month, 0) + 1
    for d, c in rows:
        if d >= start:
            tot[d.month] = tot.get(d.month, 0) + c
    avg = sum(tot.values()) / 364
    if avg <= 0 or len(n) < 12 or any(tot.get(m, 0) <= 0 for m in n):
        return None
    return {str(m): round(tot[m] / n[m] / avg, 4) for m in sorted(n)}


def cmd_check(a):
    plan = load_plan()
    fix, look = problems(plan)
    if plan["late"].get("payroll_tax") or plan["late"].get("sales_tax"):
        print("STOP: payroll tax or sales tax is already late. No forecast and no fixes. Run forecast to make the page that sends the owner to a CPA or the agency.")
        return
    for x in fix:
        print("FIX " + x)
    for x in look:
        print("LOOK " + x)
    print(f"{len(fix)} FIX, {len(look)} LOOK")
    print("NEXT: " + ("answer the FIX lines with the owner" if fix else "cash_check.py forecast"))
    sys.exit(1 if fix else 0)


def cmd_forecast(a):
    plan = load_plan()
    out = FOLDER / "Cash_Check.html"
    if plan["late"].get("payroll_tax") or plan["late"].get("sales_tax"):
        out.write_text(stop_page(plan), encoding="utf-8")
        print(f"STOP: payroll tax or sales tax is already late. {out} says who to talk to and what to bring. No forecast was made.")
        return
    fix, look = problems(plan)
    if fix:
        print("\n".join("FIX " + x for x in fix))
        sys.exit("No page yet: answer the FIX lines first.")
    sim = simulate(plan)
    t = plan["test"]
    low_case = simulate(plan, t["sales_down_pct"] / 100, int(t["days_late"]))
    for s in (sim, low_case):   # the sums must agree before anything is shown
        for x, y in zip(s["weeks"], s["weeks"][1:] + [None]):
            assert x["open"] + x["in"] - x["out"] == x["close"] and (y is None or y["open"] == x["close"])
    last = None
    lp = FOLDER / "last_time.json"
    if lp.is_file():
        last = mf.load_json(lp, "")
        if (mf.day(plan["start"]["date"]) - mf.day(last["to"])).days > 21:
            last = None
    out.write_text(build_page(plan, sim, low_case, last), encoding="utf-8")
    tone, h, p = headline(plan, sim, "en")
    lw, l2 = lowest(sim), lowest(low_case)
    save = {"made": plan["start"]["date"], "weekly_sales": plan["sales"]["weekly"], "daily_close": [to_dollars(d["close"]) for d in sim["days"]],
            "weeks": [{"start": w["start"].isoformat(), "open": to_dollars(w["open"]), "in": to_dollars(w["in"]), "out": to_dollars(w["out"]), "close": to_dollars(w["close"]), "lowest_you_can_use": to_dollars(w["use"]), "low_day": w["low_day"].isoformat()} for w in sim["weeks"]],
            "bills": [{"date": d.isoformat(), "amount": to_dollars(a_), "name": plan["bills"][i]["name"], "kind": plan["bills"][i]["kind"]} for w in sim["weeks"] for d, a_, i in w["bills"]],
            "low_case": {"lowest_you_can_use": to_dollars(l2["use"]), "date": l2["date"].isoformat()}}
    fp = FOLDER / "forecasts" / f"{plan['start']['date']}.json"
    mf.save_json(fp, save)
    print(f"{h} {p}")
    print(f"Cash you can use today: {dollars(sim['use_now'])}. Hard test (sales down {t['sales_down_pct']:g}%, {t['days_late']} days late): {dollars(l2['use'])} on {l2['date']}.")
    if paydays(plan, sim, low_case, "en"):
        print("PAYROLL " + paydays(plan, sim, low_case, "en"))
    todo, after, _ = fixes(plan, sim, "en")
    for n, (x, y) in enumerate(todo, 1):
        print(f"  {n}. {x} {y}")
    for x in look:
        print("LOOK " + x)
    print(f"Page: {out}. Saved forecast: {fp}")
    print("Studio File, section 27, cash lines:")
    print(f"- **Cash checked** (date · rough or from records · lowest day and amount · weeks short): {plan['start']['date']} · {'rough' if plan.get('rough', True) else 'from records'} · {lw['date']}, {dollars(lw['use'])} · {sum(1 for w in sim['weeks'] if w['use'] < 0)} of 13")
    print(f"- **Average week** (sales reaching the bank · everyday spending): {dollars(cents(plan['sales']['weekly']) + (cents(plan['sales'].get('cash_banked_weekly')) or 0))} · {dollars(cents(plan['everyday']['weekly']))}")
    print("NEXT: open the page with the owner, then agree the one thing they do this week")


def cmd_compare(a):
    fs = sorted((FOLDER / "forecasts").glob("*.json"))
    if not fs:
        sys.exit("There is no saved forecast yet. Make one with: cash_check.py forecast")
    f = mf.load_json(fs[-1], "")
    start = mf.day(f["made"])
    rows, misses, bal, to = None, [], cents(a.balance), mf.day(a.date) if a.date else None
    if a.files:
        res, say, wait = do_read(a)
        print("\n".join(say))
        if wait:
            print("NEXT: show the owner the lines above, then run compare again with --yes")
            sys.exit(3)
        rows = [r for r in res.get("all_rows", []) if r[0] >= start]
        if not rows:
            sys.exit(f"The files have nothing on or after {start}, when the last forecast began.")
        to = to or res["last"]
        bal = bal if bal is not None else res.get("balance")
    if bal is None or not to:
        sys.exit("Give the bank balance and its date: --balance 5120 --date 2027-01-05")
    n = (to - start).days
    if not 0 <= n < 7 * WEEKS:
        sys.exit(f"{to} is outside the last forecast, which runs from {start} for 13 weeks.")
    want = cents(f["daily_close"][n])
    fc_bills = [b for b in f["bills"] if mf.day(b["date"]) <= to]
    if rows is not None:
        real_in = sum(r[1] for r in rows if r[1] > 0 and r[0] <= to)
        full = (n + 1) // 7
        fc_in = round(sum(cents(w["in"]) for w in f["weeks"][:full]) + (cents(f["weeks"][full]["in"]) * ((n + 1) % 7) / 7 if full < WEEKS else 0))
        if abs(real_in - fc_in) > max(0.05 * fc_in, 5000):
            up = real_in > fc_in
            misses.append({"kind": "amount", "cents": real_in - fc_in, "en": f"Amount: money in was {dollars(real_in)}, {dollars(abs(real_in - fc_in))} {'more' if up else 'less'} than the forecast.", "es": f"Cantidad: entraron {dollars(real_in)}, {dollars(abs(real_in - fc_in))} {'más' if up else 'menos'} que el pronóstico."})
        out = [[r[0], -r[1], cr.payee(r[2]), cr.guess(r[2]) or "supplier", False] for r in rows if r[1] < 0 and r[0] <= to]
        nm = lambda b, L: bill_label(b, L)
        for b in fc_bills:
            d, amt = mf.day(b["date"]), cents(b["amount"])
            same = [o for o in out if not o[4] and (o[2] == b["name"].lower() or (b["kind"] not in ("supplier", "other", "owner") and o[3] == b["kind"])) and abs((o[0] - d).days) <= 12]
            if not same:
                if (to - d).days >= 3:
                    misses.append({"kind": "timing", "cents": amt, "en": f"Timing: {nm(b, 'en')} ({dollars(amt)}, planned for {say_date(d)}) has not gone out yet, so it is still to come.", "es": f"Fecha: {nm(b, 'es')} ({dollars(amt)}, para el {say_date(d, 'es')}) todavía no sale, así que falta pagarla."})
                continue
            o = min(same, key=lambda o: (abs((o[0] - d).days), abs(o[1] - amt)))
            o[4] = True
            if abs(o[1] - amt) > max(0.1 * amt, 2500):
                misses.append({"kind": "amount", "cents": amt - o[1], "en": f"Amount: {nm(b, 'en')} was {dollars(o[1])}, not {dollars(amt)}.", "es": f"Cantidad: {nm(b, 'es')} fue de {dollars(o[1])}, no de {dollars(amt)}."})
            elif abs((o[0] - d).days) > 3:
                misses.append({"kind": "timing", "cents": 0, "en": f"Timing: {nm(b, 'en')} went out {say_date(o[0])}, not {say_date(d)}.", "es": f"Fecha: {nm(b, 'es')} salió el {say_date(o[0], 'es')}, no el {say_date(d, 'es')}."})
        for o in out:
            if not o[4] and o[1] > 30000 and (o[3] != "supplier" or o[1] > 100000):
                misses.append({"kind": "missing", "cents": -o[1], "en": f"Missing: {dollars(o[1])} to {o[2].title()} on {say_date(o[0])} was not in the forecast.", "es": f"Faltaba: {dollars(o[1])} a {o[2].title()} el {say_date(o[0], 'es')} no estaba en el pronóstico."})
        misses.sort(key=lambda m: -abs(m["cents"]))
    d = {"made": f["made"], "to": to.isoformat(), "forecast_close": want, "actual_close": bal, "difference": bal - want, "misses": misses}
    mf.save_json(FOLDER / "last_time.json", d)
    print(f"Forecast made {start}. By {to}: forecast {dollars(want)}, actual {dollars(bal)}, difference {dollars(bal - want, sign=True)}.")
    for m in misses:
        print("- " + m["en"])
    if rows is None:
        print("With only a balance, the reason cannot be seen. Ask what was bigger, later or not expected.")
    print("NEXT: correct cash.json for each miss (a new amount, a new date, a missing bill), then run read with the new export, or set the new balance and start date, and forecast again")


def cmd_factors(a):
    """Reads a saved copy of the Census page. Every row must give one number for each month in the heading."""
    text = Path(a.file).read_text(encoding="utf-8", errors="replace")
    heads = re.findall(r"\b([A-Z][a-z]{2}) (\d{2})\b", next((l for l in text.splitlines() if len(re.findall(r"\b[A-Z][a-z]{2} \d{2}\b", l)) >= 12), ""))
    months = [f"20{y}-{mf.MON[m.lower()]:02d}" for m, y in heads if m.lower() in mf.MON]
    got = {}
    for l in text.splitlines():
        m = re.match(r"\s*(\d{3,5})\s", l)
        nums = re.findall(r"(?<![\d.])\d\.\d{3}(?!\d)", l)
        if m and m[1] in CENSUS["factors"] and len(nums) == len(months):
            got[m[1]] = [float(x) for x in nums][-12:]
    rev = re.search(r"Last Revised:\s*(\w+ \d{1,2}, \d{4})", text)
    if set(got) != set(CENSUS["factors"]) or not rev or len(months) < 12:
        sys.exit("That is not the Census factor table this tool knows. Nothing changed: the built-in table stays in use.")
    mf.save_json(FOLDER / "census.json", {"revised": rev[1], "url": CENSUS["url"], "months": months[-12:], "factors": got})
    print(f"Census factors revised {rev[1]} are now used, months {months[-12]} to {months[-1]}.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new")
    p.add_argument("--name", default="")
    p.add_argument("--type", default="")
    p.add_argument("--state", default="")
    p.add_argument("--lang", choices=("en", "es"), default="en")
    p.add_argument("--today")
    p.add_argument("--again", action="store_true")
    for c in ("read", "compare"):
        p = sub.add_parser(c)
        p.add_argument("files", nargs="+" if c == "read" else "*")
        p.add_argument("--yes", action="store_true")
        for o in ("--flip", "--card", "--bank", "--columns", "--one-time"):
            p.add_argument(o, action="append")
        if c == "compare":
            p.add_argument("--balance")
            p.add_argument("--date")
    sub.add_parser("check")
    sub.add_parser("forecast")
    sub.add_parser("factors").add_argument("file")
    sub.add_parser("version")
    a = ap.parse_args()
    if a.cmd == "version":
        print(f"Cash Check scripts {VERSION}")
        return
    {"new": cmd_new, "read": cmd_read, "check": cmd_check, "forecast": cmd_forecast, "compare": cmd_compare, "factors": cmd_factors}[a.cmd](a)


if __name__ == "__main__":
    main()
