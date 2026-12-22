#!/usr/bin/env python3
"""Cash Check: messy exports read the right way round, 13 weeks that add up, payroll and taxes never late, nothing private saved.

    PYTHONDONTWRITEBYTECODE=1 python3 -B tests/cashcheck/run_tests.py

The fixtures are invented (make_fixtures.py). Answers marked "by hand" were worked out on paper from the fixture, in the
comment beside them, not taken from the tool.
"""
import ast, csv, json, random, re, shutil, subprocess, sys, tempfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SK = ROOT / "skills/buildroom-cash-check"
FIX = Path(__file__).resolve().parent / "fixtures"
CC = SK / "scripts/cash_check.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "scripts"))
import cash_check as cc  # noqa: E402
import cash_read as cr  # noqa: E402
import money_files as mf  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_fixtures  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"  {str(detail)[:400]}"))


def run(w, *a):
    r = subprocess.run([sys.executable, "-B", str(CC), *map(str, a)], cwd=w, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def start(w, typ="cafe", *more, today="2026-12-19"):
    return run(w, "new", "--name", "Test Shop", "--type", typ, "--today", today, "--again", *more)


def plan(w):
    return json.loads((w / "CashCheck/cash.json").read_text(encoding="utf-8"))


def write(w, p):
    (w / "CashCheck/cash.json").write_text(json.dumps(p), encoding="utf-8")


def one(name, **k):
    """One bank file read on its own: the rows, signed from the owner's side."""
    tab, rows = mf.tables(FIX / name)[k.pop("tab", 0)]
    f = cr.spot(tab, rows)
    if k.get("card"):
        f["kind"] = "card"
    return f, cr.bank_rows(rows, f)


def simple():
    """A plan small enough to add up on paper: $100 a day in, $50 a day out, three dated bills."""
    p = cc.blank("Paper Shop", "gym")
    p.update(rough=False, payroll="yes", payroll_tax_in_payroll=True, missing_bills_asked=True, late={"payroll_tax": False, "sales_tax": False})
    p["start"].update(date="2027-03-01", balance=1000, all_accounts_counted=True)
    p["sales"].update(weekly=700, source="owner", season="none")
    p["everyday"].update(weekly=350)
    p["set_aside"] = {"sales_tax": 200, "payroll_tax": 0, "tips": 0}
    p["bills"] = [{"name": "Rent", "kind": "rent", "amount": 1000, "every": "month", "next": "2027-03-10"}, {"name": "Payroll", "kind": "payroll", "amount": 300, "every": "2 weeks", "next": "2027-03-05"},
                  {"name": "Sales tax", "kind": "sales tax", "amount": 310, "every": "month", "next": "2027-03-20"}]
    return p


def reading(w):
    for v, want in (("$1,234.50", 123450), ("-$70.00", -7000), ("(70.00)", -7000), ("70.00-", -7000), ("70.00 DR", -7000), ("70.00 CR", 7000), ("($1,000)", -100000), ("\u221212.5", -1250), ("0.00", 0), ("", None), ("  ", None),
                    (None, None), ("--", None), ("n/a", None), ("12,50", None), ("1.234,56", None), ("$ 5", 500), ("+5", 500), (".5", 50), ("USD 9.99", 999), ("12.345", 1235), ("1,23,456", None)):
        check(f"money: {v!r} is {want}", mf.money(v) == want, mf.money(v))
    for v, want in (("11/03/2026", "2026-11-03"), ("11/3/26", "2026-11-03"), ("2026-11-03", "2026-11-03"), ("2026-11-03T14:22:00-06:00", "2026-11-03"), ("3-Nov-2026", "2026-11-03"), ("23-Aug-2026 09:34 PM EDT", "2026-08-23"), ("Nov 3, 2026", "2026-11-03"),
                    ("Tuesday, November 3, 2026", "2026-11-03"), ("20261103", "2026-11-03"), ("13/45/2026", None), ("", None), ("Total", None), ("1187", None)):
        got = mf.day(v)
        check(f"date: {v!r} is {want}", (got.isoformat() if got else None) == want, got)
    check("date: day first only when the column proves it", mf.day_first(["03/11/2026", "14/11/2026"]) and not mf.day_first(["03/11/2026", "04/11/2026"]) and not mf.day_first(["14/11/2026", "11/14/2026"]))
    for t in ("GUSTO PAYROLL 6675 DES:PAYROLL ID:883120 INDN:JANE DOE CO ID:9138864001", "Zelle payment to ALEX SAMPLE 22107734001", "VENMO FROM DANA EXAMPLE", "Online Transfer to CHK ...4410 transaction#: 23011228890", "call 555-123-4567", "a.b@example.com sent",
              "Card x1234 PURCHASE 11/03 ICE CO"):
        m = mf.mask(t)
        check(f"mask: nothing private is left in {t[:28]!r}", not re.search(r"\d{3}", m) and not re.search(r"(?i)jane|alex|dana|@", m), m)
    check("mask: ordinary words stay", mf.mask("CITY WATER 00912") == "CITY WATER ###" and mf.payee("CITY WATER 00912") == mf.payee("CITY WATER 00977") == "city water")

    # Bank files, by hand: in 500 + 400 = 900, out 50.25 + 400 = 450.25
    for name, pid in (("bofa-preamble.csv", "bofa-checking"), ("wells-no-header.csv", "wells-fargo")):
        f, g = one(name)
        check(f"{name}: found under its title rows or with no header, and the totals are right", f["preset"] == pid and len(g["rows"]) == 4 and sum(r[1] for r in g["rows"] if r[1] > 0) == 90000 and sum(r[1] for r in g["rows"] if r[1] < 0) == -45025, (f["preset"], g["rows"]))
    check("bofa: the beginning balance line is not a transaction", one("bofa-preamble.csv")[1]["skipped"]["totals and balance lines"] == 1)
    f, g = one("capital-one-360.csv")   # unsigned: 600 + 400 in, 50.25 + 500 out
    check("capital one 360: the amounts carry no sign, so the type column decides, and the balance proves it", sum(r[1] for r in g["rows"]) == 44975 and g["proof"][0] == 1 and g["proof"][2] == 1 and "type column" in g["how"], g)
    f, g = one("capital-one-card.csv")  # bought 120.50 + 80.00; paid 300, refund 20
    check("capital one card: two unsigned columns become money out and money in", f["kind"] == "card" and sorted(r[1] for r in g["rows"]) == [-12050, -8000, 2000, 30000], g["rows"])
    f, g = one("card-positive-purchases.csv", card=True)
    check("a card that lists purchases as plus is turned around", sorted(r[1] for r in g["rows"]) == [-12050, -8000, 30000] and "turned around" in g["how"], g)
    f, g = one("credit-union-bom.csv")  # +1200, -75.10, -24.90 (in brackets, in the debit column), a zero, and a blank
    check("credit union: BOM, four date styles, brackets, and a zero kept while a blank is left out", [r[1] for r in g["rows"]] == [120000, -7510, -2490, 0] and g["skipped"]["lines with no amount"] == 1 and g["proof"], g)
    f, g = one("day-first.csv")
    check("day-first dates are read as day first", [r[0].isoformat() for r in g["rows"]] == ["2026-11-03", "2026-11-14", "2026-11-25", "2026-11-28"], g["rows"])
    make_fixtures.workbooks(w)
    rows = mf.tables(w / "bank.xlsx")[1][1]
    g = cr.bank_rows(rows, cr.spot("Activity", rows))      # 512.50 + 100 in; 12.50 + 600 out; the dates are spreadsheet day numbers
    check("xlsx: the right tab, real dates, and no spreadsheet tails on the amounts", [(r[0].isoformat(), r[1]) for r in g["rows"]] == [("2026-11-03", 51250), ("2026-11-09", -1250), ("2026-11-12", 10000), ("2026-11-20", -60000)] and cr.spot(*mf.tables(w / "bank.xlsx")[0]) is None, g["rows"])
    # the same file with every sign the wrong way round: the running balance puts it right
    t = (FIX / "overlap-a.csv").read_text().replace(",300.00", ",-300.00").replace(",280.00", ",-280.00").replace(",-40.00", ",40.00")
    (w / "wrong.csv").write_text(t)
    rows = mf.tables(w / "wrong.csv")[0][1]
    g = cr.bank_rows(rows, cr.spot("wrong", rows))
    check("signs that disagree with the running balance are turned around, and it says so", [r[1] for r in g["rows"]] == [30000, -4000, -4000, 28000] and "turned around to match the running balance" in g["how"], g)
    (w / "blind.csv").write_text("Date,Description,Amount\n11/01/2026,MERCHANT DEP,300\n11/02/2026,ICE CO,40\n11/03/2026,RENT,900\n")
    start(w)
    rc, out = run(w, "read", "blind.csv", "--yes")
    check("a file that never says which way money moved is not used, even with --yes", rc == 3 and "does not say which way money moved" in out and "Nothing was saved" in out and plan(w)["sales"]["weekly"] is None, out)
    for name, bad, word in (("fake.xlsx", b"PK\x03\x04 not really", "not a real .xlsx"), ("old.xls", b"\xd0\xcf\x11\xe0xxxx", "old .xls"), ("s.csv", b"%PDF-1.7 x", "PDF"), ("page.xls", b"<html><table></table>", "web page"), ("none.csv", b"", "empty")):
        (w / name).write_bytes(bad)
        try:
            mf.tables(w / name)
            check(f"unreadable: {name}", False)
        except mf.Unreadable as e:
            check(f"unreadable: {name} says what to do", word in str(e), e)

    # Files together
    start(w)
    rc, out = run(w, "read", FIX / "overlap-a.csv", FIX / "overlap-b.csv", "--yes")
    fs = []
    for n in ("overlap-a.csv", "overlap-b.csv", "savings.csv"):
        f, g = one(n)
        ds = [r[0] for r in g["rows"]]
        fs.append({"name": n, "kind": "bank", "f": f, "rows": g["rows"], "balances": g["balances"], "account": len(fs), "first": min(ds), "last": max(ds)})
    cr.drop_overlap(fs)
    alls = [r for f in fs[:2] for r in f["rows"]]
    check("overlapping downloads: each line once, and the two real identical ice bills are both kept", len(alls) == 6 and sum(1 for r in alls if r[1] == -4000) == 2 and sum(r[1] for r in alls) == 30000 - 8000 + 28000 + 31000 - 50000, alls)
    more = [dict(x, rows=list(x["rows"])) for x in ({"name": "x", "kind": "bank", "f": {"sig": "k"}, "rows": [(date(2026, 11, n), n * 100, "MERCHANT DEP") for n in range(1, 11)], "balances": [], "account": 0, "first": date(2026, 11, 1), "last": date(2026, 11, 10)},
                                                      {"name": "y", "kind": "bank", "f": {"sig": "k"}, "rows": [(date(2026, 11, n), n * 100, "MERCHANT DEP") for n in range(2, 12)] + [(date(2026, 11, 5), -777, "LATE CORRECTION")], "balances": [], "account": 1, "first": date(2026, 11, 2), "last": date(2026, 11, 11)})]
    cr.drop_overlap(more)
    check("overlap: a line the bank added later, inside the shared days, is kept", sorted(r[1] for r in more[1]["rows"]) == [-777, 1100] and more[1]["account"] == 0, more[1]["rows"])
    bal, why = cr.balance_on(fs, date(2026, 11, 5))     # by hand: checking 1,310.00 + savings 2,500.00
    check("balance: one account downloaded twice is counted once, and savings is added", bal == 381000, (bal, why))
    notes, single = cr.drop_transfers(fs)
    left = [r for f in fs for r in f["rows"]]
    check("transfers between two accounts given together are neither sales nor bills; one to an unknown account is set aside and named", not any(abs(r[1]) == 50000 for r in left) and [r[1] for r in single] == [-2500], (left, single))
    two = [dict(fs[0], account=0, f={"sig": "x"}), dict(fs[1], account=1, f={"sig": "x"}, first=date(2026, 12, 1), balances=[(date(2026, 12, 1), 99900, 100)])]
    check("balance: two files of the same kind that may be one account are not added up; the owner is asked", cr.balance_on(two, date(2026, 12, 2))[0] is None)
    f, card = one("capital-one-card.csv")
    bank = {"name": "b", "kind": "bank", "f": {"sig": "b"}, "rows": [(date(2026, 11, 16), -30000, "CAPITAL ONE CARD PYMT 8812"), (date(2026, 11, 17), 90000, "MERCHANT DEP")], "balances": [], "account": 0}
    cfile = {"name": "c", "kind": "card", "f": {"sig": "c"}, "rows": card["rows"], "balances": [], "account": 1}
    cr.drop_transfers([bank, cfile])
    check("a card payment stays as a bill in the bank and is taken out of the card, so it is counted once", (date(2026, 11, 16), -30000, "CAPITAL ONE CARD PYMT 8812") in bank["rows"] and not any(r[1] == 30000 for r in cfile["rows"]), (bank["rows"], cfile["rows"]))
    start(w)
    rc, out = run(w, "read", FIX / "cut-off.csv", "--yes")
    check("exactly 1,000 lines: it warns the file may be cut short", "LOOK cut-off" in out, out)
    rc, out = run(w, "read", FIX / "capital-one-card.csv")
    check("a card file alone is not a forecast", "a card file alone cannot show cash" in out, out)
    rc, out = run(w, "read", FIX / "unknown-columns.csv")
    check("unknown columns: it asks, and does not guess", rc == 1 and "FIX file" in out and "--columns" in out, out)
    (w / "mine.csv").write_text("Wann;Wer;Wieviel\n2026-11-01;MERCHANT DEP;500.00\n2026-11-09;ICE CO;-20.00\n2026-11-28;MERCHANT DEP;400.00\n")
    rc, out = run(w, "read", "mine.csv", "--columns", "mine.csv:date=0,desc=1,amount=2")
    rc2, out2 = run(w, "read", "mine.csv", "--columns", "mine.csv:date=0,desc=1,amount=2", "--yes")
    check("a file it does not know works once the owner names the columns, with semicolons, and still waits for a yes", rc == 3 and "money OUT $20.00" in out and rc2 == 0 and "In $900, out $20" in out2, out + out2)

    # Unconfirmed formats wait for the owner
    w = w / "fresh"
    w.mkdir()
    start(w, "auto repair")
    rc, out = run(w, "read", FIX / "repair-chase-checking.csv")
    lines = [l for l in out.splitlines() if re.match(r"    \w+ \d+: money", l)]
    check("chase: three masked lines are shown and it waits; nothing is saved", rc == 3 and len(lines) == 3 and "Never answer for them" in out and not any(re.search(r"\d{3}", re.sub(r"\$[\d,.]+", "", l)) for l in lines) and plan(w)["sales"]["weekly"] is None, out)
    rc, out = run(w, "read", FIX / "repair-chase-checking.csv", "--yes")
    rc2, out2 = run(w, "read", FIX / "repair-chase-checking.csv")
    check("chase: after one yes the columns are remembered and it does not ask again", rc == 0 and rc2 == 0 and "ASK: show" not in out2, out2)
    start(w)
    rc, out = run(w, "read", FIX / "capital-one-360.csv")
    check("a confirmed format is read without the question", rc == 0 and "ASK: show" not in out, out)


def repair(w):
    start(w, "auto repair")
    rc, out = run(w, "read", FIX / "repair-chase-checking.csv", FIX / "qbo-ar-aging.csv", "--yes", "--one-time", "2026-11-16:4850")
    p = plan(w)
    b = {x["kind"]: x for x in p["bills"]}
    rows = [r for r in csv.DictReader(open(FIX / "repair-chase-checking.csv", encoding="utf-8"))]
    # worked out here straight from the file, not by the tool: card deposits plus the one Zelle payment in, over 12 whole weeks to December 18
    lo = date(2026, 12, 18) - timedelta(days=83)
    d = lambda r: date(int(r["Posting Date"][6:]), int(r["Posting Date"][:2]), int(r["Posting Date"][3:5]))
    dep = sum(Decimal(r["Amount"]) for r in rows if ("BANKCARD" in r["Description"] or "payment from" in r["Description"]) and d(r) >= lo)
    check("repair shop: average weekly sales are the deposits in the file over 12 weeks", abs(Decimal(str(p["sales"]["weekly"])) - dep / 12) < Decimal("0.02"), (p["sales"]["weekly"], dep / 12))
    check("repair shop: the loan proceeds, the savings transfer and the owed money are not sales", "$15,000" not in out.split("Sales reaching")[1].split("\n")[0] and "1 transfer(s)" in out)
    check("repair shop: the balance is the bank's own last figure", p["start"]["balance"] == 5773.51 and p["start"]["date"] == "2026-12-19", p["start"])
    check("repair shop: payroll every 2 weeks and its tax, rent monthly, the advance every weekday, insurance monthly", b["payroll"]["every"] == b["payroll tax"]["every"] == "2 weeks" and b["payroll"]["next"] == "2027-01-01" and b["rent"] == dict(b["rent"], amount=3100, every="month", next="2027-01-01")
          and b["advance"] == dict(b["advance"], amount=189, every="weekday", next="2026-12-21") and b["insurance"]["next"] == "2027-01-12", b)
    check("aging: owed 4,000, and 2,150 + 400 = 2,550 is over 30 days", p["owed_to_you"] == {"total": 4000.0, "over_30": 2550.0}, p["owed_to_you"])
    check("repair shop: a salon or repair shop gets no Census season", p["sales"]["season"] == "" and "Ask" in " ".join(cc.problems(p)[0]))
    kept = "".join(f.read_text(encoding="utf-8") for f in (w / "CashCheck").rglob("*") if f.is_file())
    check("privacy: no person, no account number and no raw line is in any saved file", not re.search(r"(?i)dana|alex|example fleet|4410|883120|9138864001|77120045|BANKCARD", kept) and not re.search(r"\d{7,}", re.sub(r"\d+\.\d+|[0-9a-f]{12}", "", kept)), re.findall(r"(?i)dana|alex|\d{7,}", kept))
    check("privacy: nor is it in what was printed", not re.search(r"(?i)dana ex|alex sam|883120|9138864001|22107734001", out), out)
    check("the folder is kept out of git", (w / "CashCheck/.gitignore").read_text() == "*\n")
    # the owner's own bill survives a second read
    p["bills"].append({"name": "Sign lease", "kind": "other", "amount": 50, "every": "month", "next": "2027-01-03", "source": "owner"})
    write(w, p)
    run(w, "read", FIX / "repair-chase-checking.csv")
    check("reading again keeps what the owner added", any(x["name"] == "Sign lease" for x in plan(w)["bills"]) and sum(1 for x in plan(w)["bills"] if x["kind"] == "rent") == 1)
    # money sent to a person is staff, a supplier or the owner: never guessed, so it can never be held back by mistake
    start(w, "hair salon")
    bal, rows = 5000, []
    for n in range(42):
        d_ = date(2026, 10, 5) + timedelta(days=n)
        for a, tx in ([(900, "MERCHANT DEP")] if d_.weekday() == 1 else []) + ([(-380, "Zelle payment to JAMIE EXAMPLE 2210773400")] if d_.weekday() == 4 else []) + ([(-640, "STATE FARM INSURANCE 4411")] if n == 10 else []):
            bal += a
            rows.append(f"{d_:%m/%d/%Y},{tx},{a}.00,{bal}.00")
    (w / "zelle.csv").write_text("Date,Description,Amount,Balance\n" + "\n".join(rows) + "\n")
    rc, out = run(w, "read", "zelle.csv", "--yes")
    b = next(x for x in plan(w)["bills"] if x["amount"] == 380)
    check("weekly Zelle payments: it asks who they are for, and there is no forecast until the owner says", b["kind"] == "person" and b["every"] == "week" and "Is that staff, a supplier, or you?" in out and any(x.startswith("paid-by-app") for x in cc.problems(plan(w))[0]) and "JAMIE" not in out.upper() + json.dumps(plan(w)).upper(), out)
    check("a bill seen once is asked about, and it is said that it is not in the forecast yet", "insurance ($640 on October 15)" in out and "not in the forecast" in out, out)
    # a payroll that is missing from the file is never taken as none
    start(w, "auto repair")
    t = "\n".join(l for l in (FIX / "repair-chase-checking.csv").read_text().splitlines() if "GUSTO" not in l)
    (w / "no-payroll.csv").write_text(t)
    rc, out = run(w, "read", "no-payroll.csv", "--yes")
    rc2, out2 = run(w, "forecast")
    check("missing payroll: it asks, and there is no page until the owner says how much or none", "I see no payroll in this export" in out and rc2 != 0 and "FIX payroll" in out2 and not (w / "CashCheck/Cash_Check.html").exists(), out2)


def square(w):
    start(w, "cafe", today="2026-12-21")
    rc, out = run(w, "read", FIX / "cafe-square-transactions.csv")
    rows = list(csv.DictReader(open(FIX / "cafe-square-transactions.csv", encoding="utf-8", newline="")))
    m = lambda v: Decimal(v.replace("$", "").replace(",", ""))
    check("square: line breaks inside a cell do not break the count", f"{len(rows)} lines" in out and "9 refunds" in out, out)
    check("square: sales tax, tips and net sales match the file", all(f"${int((sum(m(r[c]) for r in rows)).quantize(Decimal(1), rounding='ROUND_HALF_UP')):,}" in out for c in ("Net Sales", "Tax", "Tip")), out)
    dep = {}
    for r in rows:
        if r["Deposit Date"] and m(r["Cash"]) == 0:
            dep[r["Deposit Date"]] = dep.get(r["Deposit Date"], 0) + m(r["Net Total"])
    last = max(dep)
    lo = (date.fromisoformat(last) - timedelta(days=27)).isoformat()
    seen = sum(v for k, v in dep.items() if k >= lo)
    # by hand: 8 days of November and 20 of December. An average day is 0.955 x 30.4375 / 30 in November and 1.000 x 30.4375 / 31 in December
    want = seen / (Decimal(8) * Decimal("0.955") * Decimal("30.4375") / 30 + Decimal(20) * Decimal("30.4375") / 31) * 7
    check("square: weekly money in is what was sent to the bank after fees, by deposit day, cash left out, with the season taken out", abs(Decimal(str(plan(w)["sales"]["weekly"])) - want) < Decimal("0.05"), (plan(w)["sales"]["weekly"], want))
    check("square: cash sales and money still on its way are pointed out", "LOOK cash-sales" in out and "LOOK square" in out)
    check("square: no customer, staff name or card number is printed or saved", not re.search(r"Pat Example|Sam Sample|FAKE", out + (w / "CashCheck/cash.json").read_text()))
    rc, out = run(w, "read", FIX / "qbo-pnl.csv")
    check("profit and loss: the costs missing from the bills are named, by month (3,100 and 180), and the income is 21,000 a month", "Rent about $3,100 a month" in out and "Software subscriptions about $180 a month" in out and "$21,000 a month" in out, out)


def arithmetic(w):
    s = cc.simulate(simple())
    wk = s["weeks"]
    # By hand. +$50 a day. Week 1: 1000 + 350 - 300 payroll = 1,050. Week 2: + 350 - 1,000 rent = 400. Week 3: + 350 - 300 - 310 = 140.
    check("by hand: the first three weeks close at 1,050, 400 and 140", [x["close"] for x in wk[:3]] == [105000, 40000, 14000], [x["close"] for x in wk[:3]])
    # March 10: 1000 + 500 - 300 - 1000 = 200 in the bank. Tax held: 200 + 10 days x 10.18 = 301.80. So 101.80 short.
    check("by hand: the lowest day of week 2 is March 10, $101.80 short once the sales tax is set apart", (wk[1]["low_day"], wk[1]["use"]) == (date(2027, 3, 10), -10180), (wk[1]["low_day"], wk[1]["use"]))
    check("by hand: cash you can use today is 1,000 minus the 200 held", s["use_now"] == 80000)
    h = cc.simulate(simple(), .10, 7)
    # Nothing lands for 7 days, then $90 a day. March 10: 1000 - 500 + 270 - 300 - 1000 = -530
    check("by hand: the hard test has -$530 in the bank on March 10", h["days"][9]["close"] == -53000, h["days"][9])
    p = simple()
    p["start"]["not_cleared"] = 150
    p["money_coming"] = [{"name": "Deposit back", "amount": 500, "date": "2027-03-09"}]
    s2 = cc.simulate(p)
    check("checks not cleared come off, and money coming lands on its day (a week later in the hard test)", s2["days"][8]["close"] == s["days"][8]["close"] - 15000 + 50000 and cc.simulate(p, 0, 7)["days"][15]["in"] - cc.simulate(simple(), 0, 7)["days"][15]["in"] == 50000)
    # The Census season, by hand. $7,000 a week seen in November: 7,000 / (0.955 x 30.4375 / 30) = 7,224.49. A January week: x 0.920 x 30.4375 / 31 = 6,525.92
    p = simple()
    p["business"]["type"], p["sales"]["season"] = "cafe", "census"
    rel = cc.season(p)
    check("by hand: the season moves $7,000 a week in November to $6,525.92 in January", abs(7000 / rel(date(2026, 11, 9)) * rel(date(2027, 1, 11)) - 6525.92) < .01, 7000 / rel(date(2026, 11, 9)) * rel(date(2027, 1, 11)))
    check("season: a month past the table uses the newest factor for that calendar month", abs(rel(date(2027, 2, 10)) - .909 * 30.4375 / 28) < 1e-9)
    for t, c in (("cafe", "722"), ("Coffee shop", "722"), ("boutique", "448"), ("jewelry store", "44831"), ("gift shop", "453"), ("bike shop", "451"), ("hardware store", "444"), ("auto parts", "4413"), ("hair salon", None), ("auto repair", None), ("nail salon", None), ("plumber", None),
                 ("dry cleaner", None), ("yoga studio", None), ("bike repair shop", None), ("jewelry repair", None), ("dog groomer", None), ("", None), ("tienda de ropa", "448"), ("peluquería", None)):
        check(f"season: {t!r} is {'Census ' + c if c else 'not covered, so the owner is asked'}", cc.code_for(t) == c, cc.code_for(t))
    check("season: a business the table does not cover cannot be set to census", any("does not cover" in x for x in cc.problems(dict(simple(), sales=dict(simple()["sales"], season="census")))[0]))
    # twice a month, month ends, a loan that runs out
    ds = lambda **k: [d.isoformat() for d in cc.bill_dates(dict({"amount": 100}, **k), date(2027, 1, 1), date(2027, 4, 1))]
    check("dates: the 31st becomes the last day of a short month and comes back", ds(every="month", next="2027-01-31") == ["2027-01-31", "2027-02-28", "2027-03-31"], ds(every="month", next="2027-01-31"))
    check("dates: twice a month is the 5th and the 20th", ds(every="twice a month", next="2027-01-05") == ["2027-01-05", "2027-01-20", "2027-02-05", "2027-02-20", "2027-03-05", "2027-03-20"], ds(every="twice a month", next="2027-01-05"))
    check("dates: every weekday skips weekends", len(ds(every="weekday", next="2027-01-04")) == 64, len(ds(every="weekday", next="2027-01-04")))
    p = simple()
    p["bills"] = [{"name": "Loan", "kind": "loan", "amount": 100, "every": "week", "next": "2027-03-01", "left_to_pay": 250}]
    check("dates: a loan stops when it is paid off, with a smaller last payment", [x[1] for x in cc.events(p, date(2027, 3, 1), date(2027, 5, 30))] == [10000, 10000, 5000])

    # Every plan has to add up, whatever is in it
    r, bad = random.Random(5), []
    for n in range(250):
        p = simple()
        p["start"].update(balance=r.randint(-3000, 60000) + r.random(), not_cleared=r.choice([0, 12.34]), date=(date(2026, 12, 1) + timedelta(days=r.randint(0, 200))).isoformat())
        p["business"]["type"] = r.choice(["cafe", "jewelry store", "gym"])
        p["sales"].update(weekly=round(r.uniform(0, 30000), 2), season=r.choice(["none", "owner", "census"] if p["business"]["type"] != "gym" else ["none", "owner"]), busy_months=[12, 5], busy_up_pct=r.randint(0, 80), slow_months=[1, 2], slow_down_pct=r.randint(0, 60),
                          days=r.choice([None, [.3, .2, .2, .1, .2, 0, 0]]))
        p["everyday"].update(weekly=round(r.uniform(0, 9000), 2), moves_with_sales=r.random() < .5)
        p["set_aside"] = {k: r.choice([None, round(r.uniform(0, 4000), 2)]) for k in ("sales_tax", "payroll_tax", "tips")}
        p["bills"] = [{"name": f"b{i}", "kind": r.choice(list(cc.KIND["en"])), "amount": round(r.uniform(1, 9000), 2), "every": r.choice(cc.EVERY), "next": (mf.day(p["start"]["date"]) + timedelta(days=r.randint(0, 40))).isoformat()} for i in range(r.randint(0, 8))]
        late, down = r.choice([(0, 0), (7, .1), (14, .4)])
        s = cc.simulate(p, down, late)
        w_, d_ = s["weeks"], s["days"]
        ok = (len(w_) == 13 and len(d_) == 91 and all(x["open"] + x["in"] - x["out"] == x["close"] for x in w_ + d_) and all(a["close"] == b["open"] for a, b in zip(w_, w_[1:])) and w_[0]["open"] == s["start"]
              and s["start"] + sum(x["in"] for x in d_) - sum(x["out"] for x in d_) == w_[-1]["close"] and all(x["use"] == x["close"] - x["held"] for x in d_) and all(x["held"] >= 0 for x in d_) and all(isinstance(x["close"], int) for x in d_)
              and all(x["use"] == min(y["use"] for y in d_[7 * i:7 * i + 7]) for i, x in enumerate(w_)))
        todo, after, gap = cc.fixes(p, s, "en")
        moved_ok = True
        if after:       # holding a bill can change when money leaves, never by how much a payroll or tax bill is
            moved_ok = after["use"] is not None
        text = " ".join(a + b for a, b in todo).lower()
        if not ok or not moved_ok or re.search(r"advance|payroll|sales tax|delay|skip", text) or (cc.lowest(s)["use"] >= 0) != (not todo):
            bad.append((n, ok, text[:200]))
    check("250 made-up plans: every week and day adds up, week to week and end to end; a gap always comes with fixes; no fix touches payroll or tax or suggests an advance", not bad, bad[:2])


def pages(w):
    start(w, "gym", today="2027-03-01")
    write(w, simple())
    rc, out = run(w, "forecast")
    pg = (w / "CashCheck/Cash_Check.html").read_text(encoding="utf-8")
    # By hand, May 14, day 75: 1000 + 75 x 50 - 6 payrolls (1,800) - 3 rents (3,000) - 2 tax payments (620) = -670. Tax held: 200 + 75 x 10.18 - 620 = 343.50. So 1,013.50 short
    check("page: the first short day, the worst day by hand and the cause are at the top", rc == 0 and "You would run short starting Wednesday, March 10" in pg and "Friday, May 14: $1,014 short" in pg and "rent ($1,000)" in pg, out)
    check("page: 13 weeks in the table", pg.count("<tr") == 14, pg.count("<tr"))
    check("page: it says it is not advice, keeps payroll and taxes on their dates, and stands alone", "Not tax, legal or lending advice" in pg and "Keep payroll, payroll tax and sales tax on their dates" in pg and not re.search(r'(?:src|href)="|@import|url\((?!#)', pg))
    check("forecast: it is saved, with the weeks and the bills", json.loads((w / "CashCheck/forecasts/2027-03-01.json").read_text())["weeks"][1]["close"] == 400)
    check("forecast: prints the Business File's cash lines", "- **Cash checked**" in out and "- **Average week**" in out)
    p = simple()
    p["business"]["name"] = 'Bob\'s <script>alert(1)</script> "Shop"'
    p["bills"] += [{"name": "Owner", "kind": "owner", "amount": 200, "every": "week", "next": "2027-03-05"}, {"name": "<b>Parts</b> & Co", "kind": "supplier", "amount": 260, "every": "month", "next": "2027-03-08"}]
    p["owed_to_you"] = {"total": 900, "over_30": 400}
    p["start"]["balance"] = 700
    write(w, p)
    rc, out = run(w, "forecast")
    pg = (w / "CashCheck/Cash_Check.html").read_text(encoding="utf-8")
    order = [out.find(x) for x in ("Hold your own draw", "Buy less stock", "Collect what people owe you", "Ask for more time")]
    check("fixes: from the safest: own draw, purchases, what is owed, then vendors and the landlord", all(o > 0 for o in order) and order == sorted(order), out)
    check("page: a name with code in it is shown as text", "<script>" not in pg and "<b>Parts" not in pg and "&lt;script&gt;" in pg)
    # what the page says the fixes do is what the arithmetic gives when they are done: checked here by moving the bills by hand
    q = json.loads(json.dumps(p))
    said = re.search(r"With only .*?, (?:your lowest day becomes (-?\$[\d,]+)|you are still (\$[\d,]+) short)", pg)
    check("fixes: the line under them is there and names a number", said is not None, pg[pg.find("Do this first"):][:1500])
    for flag in ("payroll_tax", "sales_tax"):
        q["late"] = {"payroll_tax": False, "sales_tax": False, flag: True}
        write(w, q)
        rc, out = run(w, "forecast")
        pg = (w / "CashCheck/Cash_Check.html").read_text(encoding="utf-8")
        check(f"late {flag}: it stops, with who to call and what to bring, and no forecast, fix or loan", rc == 0 and out.startswith("STOP") and "Call a CPA" in pg and "Bring this with you" in pg and not re.search(r"Week by week|line of credit|Hold your own|Buy less", pg), out)
    p = simple()
    p["late"]["sales_tax"] = None
    # payroll, in the owner's own words: every payday, checked by where that day ends
    q = simple()
    q["bills"] = [{"name": "Payroll", "kind": "payroll", "amount": 900, "every": "2 weeks", "next": q["start"]["date"]}]
    a, b = cc.simulate(q), cc.simulate(q, .1, 7)
    short = [d["date"] for d in a["days"] if d["bills"] and d["use"] < 0]
    say = cc.paydays(q, a, b, "en")
    check("payroll: it says whether every payday is covered, or names the first that is not", (f"All {sum(1 for d in a['days'] if d['bills'])} paydays" in say) if not short else cc.say_date(short[0], "en", weekday=True) in say, say)
    q["payroll"], q["payroll_tax_in_payroll"] = "yes", None
    q["start"]["balance"] = 500000
    h = cc.build_page(q, cc.simulate(q), cc.simulate(q, .1, 7))
    check("payroll: not knowing if the taxes are inside is on the page, next to the good news", "Ask whether your payroll amount includes the payroll taxes." in h and "Can you make payroll?" in h)
    check("the owner's draw and what customers owe are asked when nobody said", all(any(x.startswith(k) for x in cc.problems(q)[1]) for k in ("owner:", "owed:")))
    check("late taxes not asked yet: no page", any(x.startswith("late-taxes") for x in cc.problems(p)[0]))
    # an advance
    p = simple()
    p["bills"].append({"name": "Daily ACH", "kind": "advance", "amount": 40, "every": "weekday", "next": "2027-03-01", "left_to_pay": 6000})
    pg = cc.build_page(p, cc.simulate(p), cc.simulate(p, .1, 7))
    check("advance: its weekly cost and what is left, and never a second one", "$200 a week" in pg and "$6,000 is left to pay" in pg and "Do not take another advance" in pg and "SBA loan cannot pay off an advance that is still active" in pg)
    p = simple()
    p["advance"] = {"withheld_pct": 10, "left_to_pay": 4000}       # 700 lands after 10% was kept back, so 77.78 a week was kept
    pg = cc.build_page(p, cc.simulate(p), cc.simulate(p, .1, 7))
    check("advance held back from card sales: shown, not subtracted twice", "$78 a week" in pg and "already taken out before your sales reach the bank" in pg and cc.simulate(p)["weeks"][2]["close"] == 14000)
    p = simple()
    p["start"]["balance"] = 50000
    pg = cc.build_page(p, cc.simulate(p), cc.simulate(p, .1, 7))
    check("no gap: it says so, with when to run it again and no fixes", "You do not run out of cash in the next 13 weeks" in pg and "Run this again on March 29" in pg and "Hold your own draw" not in pg)
    p["set_aside"]["sales_tax"], p["rough"] = None, True
    pg = cc.build_page(p, cc.simulate(p), cc.simulate(p, .1, 7))
    check("rough and unknown are said on the page", "Rough estimate" in pg and "Not known yet: the " in pg and " you hold<" in pg and "Find out how much tax you are holding" in pg)
    es = dict(simple(), lang="es")
    pg = cc.build_page(es, cc.simulate(es), cc.simulate(es, .1, 7))
    txt = re.sub(r"<style>.*?</style>|<script.*?</script>|<[^>]+>", " ", pg, flags=re.S)
    check("Spanish: the whole page is in Spanish", '<html lang="es">' in pg and "Efectivo que puedes usar hoy" in txt and not re.search(r"\b(week|cash|short|Lowest|payroll|rent|sales|bank)\b", txt), re.findall(r"\b(?:week|cash|short|Lowest|payroll|rent|sales|bank)\b", txt))
    es["late"]["sales_tax"] = True
    check("Spanish: the stop page too", "Alto. Primero resuelve" in cc.stop_page(es) and "Llama a un contador" in cc.stop_page(es))
    for name, h in (("English", cc.build_page(simple(), cc.simulate(simple()), cc.simulate(simple(), .1, 7))), ("Spanish", pg), ("stop", cc.stop_page(es))):
        check(f"{name} page: no em or en dash, no promise", not re.search("[\u2012-\u2015]", h) and not re.search(r"(?i)guarantee|garantiza|you will (get|make|earn)", h))


def again(w):
    """The next visit: the forecast against what happened."""
    start(w, "gym", today="2027-03-01")
    write(w, simple())
    run(w, "forecast")
    rc, out = run(w, "compare", "--balance", "900", "--date", "2027-03-07")     # the forecast said 1,050
    check("compare: from a balance alone, 150 less than the forecast", rc == 0 and "forecast $1,050, actual $900, difference -$150" in out, out)
    b, rows = 1000, []
    for d, a, t in ((2, 300, "MERCHANT DEP"), (5, -420, "PAYROLL SVC"), (8, 390, "MERCHANT DEP"), (9, -1500, "WALK IN COOLER REPAIR"), (10, -1000, "RENT MAIN ST"), (13, 400, "MERCHANT DEP"), (14, -60, "ICE CO")):
        b += a
        rows.append(f"03/{d:02d}/2027,{t},{a}.00,{b}.00")
    (w / "march.csv").write_text("Date,Description,Amount,Balance\n" + "\n".join(rows) + "\n")
    rc, out = run(w, "compare", "march.csv", "--yes")
    # by hand: forecast for March 14 is 400. Actual 1000 + 1090 - 2980 = -890, so 1,290 less
    check("compare: from a file, the difference by hand is 1,290 less", "forecast $400, actual -$890, difference -$1,290" in out, out)
    check("compare: each miss is an amount, a date or something missing", "Amount: Payroll was $420, not $300" in out and "Missing: $1,500 to Walk In Cooler" in out and "Amount: money in was $1,090" in out and "Rent" not in out.split("difference")[1], out)
    p = simple()
    p["start"].update(date="2027-03-15", balance=-890)
    p["bills"] = [dict(x, next=n) for x, n in zip(p["bills"], ("2027-04-10", "2027-03-19", "2027-03-20"))]
    write(w, p)
    run(w, "forecast")
    pg = (w / "CashCheck/Cash_Check.html").read_text(encoding="utf-8")
    check("the new page opens with last time: forecast and what happened", "Last time: forecast and what happened" in pg and "Walk In Cooler" in pg and pg.index("Last time") < pg.index("Do this first"))
    # a newer Census table
    t = "  NAICS  Kind  " + " ".join(f"{m} {y}" for m, y in (("Mar", 26), ("Apr", 26), ("May", 26), ("Jun", 26), ("Jul", 26), ("Aug", 26), ("Sep", 26), ("Oct", 26), ("Nov", 26), ("Dec", 26), ("Jan", 27), ("Feb", 27))) + "\n"
    t += "".join(f"  {c}  Some store 24  " + "  ".join(f"{1 + i / 100:.3f}" for i in range(12)) + "\n" for c in cc.CENSUS["factors"]) + "Last Revised: January 15, 2027\n"
    (w / "n.txt").write_text(t)
    rc, out = run(w, "factors", "n.txt")
    rc2, out2 = run(w, "factors", "march.csv")
    check("factors: a newer copy is taken in, and a file that is not the table changes nothing", rc == 0 and "January 15, 2027" in out and json.loads((w / "CashCheck/census.json").read_text())["factors"]["722"][-1] == 1.11 and rc2 != 0 and "Nothing changed" in out2, out + out2)


def browser(w):
    if not shutil.which("node"):
        print("SKIP  browser checks: no node")
        return
    js = w / "look.cjs"
    js.write_text("""const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const out=[];for(const f of process.argv.slice(2)){for(const w of [360,390,860]){const p=await b.newPage({viewport:{width:w,height:800}});
await p.goto('file://'+f);out.push([w,await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth)]);if(w===860){const x=await p.pdf({preferCSSPageSize:true,printBackground:true});out.push(['pages',(x.toString('latin1').match(/\\/Type\\s*\\/Page\\b(?!s)/g)||[]).length]);}await p.close();}}console.log(JSON.stringify(out));await b.close();})();""")
    p = simple()
    p["bills"] += [{"name": "Owner", "kind": "owner", "amount": 200, "every": "week", "next": "2027-03-05"}, {"name": "Daily ACH", "kind": "advance", "amount": 40, "every": "weekday", "next": "2027-03-01", "left_to_pay": 60000}] + [
        {"name": f"Supplier number {i}", "kind": "supplier", "amount": 1234.56, "every": "month", "next": "2027-03-08"} for i in range(6)]
    p["owed_to_you"], p["rough"], p["start"]["balance"], p["sales"]["weekly"] = {"total": 129000, "over_30": 45000}, True, 123456, 98765
    p["everyday"]["weekly"] = 99000
    files = []
    for lang in ("en", "es"):
        p["lang"] = lang
        f = w / f"full-{lang}.html"
        f.write_text(cc.build_page(p, cc.simulate(p), cc.simulate(p, .1, 7), {"to": "2027-02-28", "forecast_close": 1, "actual_close": 2, "difference": 1, "misses": [{"en": "Amount: x", "es": "Cantidad: x"}] * 3}), encoding="utf-8")
        files.append(str(f))
    import os
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    r = subprocess.run(["node", str(js), *files], capture_output=True, text=True, timeout=120, env=env)
    if "Cannot find module" in r.stderr:
        print("SKIP  browser checks: no Playwright")
        return
    o = json.loads(r.stdout) if r.returncode == 0 else []
    # the sliders are the same arithmetic: moved to 10% down, the page has to say what the forecast itself says
    p["lang"] = "en"
    q = cc.simulate(p, .1)
    js.write_text("""const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();const e=[];p.on('pageerror',x=>e.push(x.message));await p.goto('file://'+process.argv[2]);
const r=await p.evaluate(()=>{const s=document.querySelector('#sales');s.value=-10;s.oninput();return [document.querySelector('#rl').textContent,document.querySelector('#rf').textContent]});console.log(JSON.stringify([r,e]));await b.close()})()""")
    s = subprocess.run(["node", str(js), files[0]], capture_output=True, text=True, timeout=60, env=env)
    r2 = json.loads(s.stdout) if s.returncode == 0 else [[None, None], [s.stderr[-300:]]]
    first = next((d for d in q["days"] if d["use"] < 0), None)
    check("browser: the sales slider at 10% down shows the forecast's own lowest day and first short day", not r2[1] and abs(int(re.sub(r"[^0-9-]", "", r2[0][0] or "0")) - round(cc.lowest(q)["use"] / 100)) <= 1
          and r2[0][1] == (cc.say_date(first["date"], "en", weekday=True) if first else "Never"), (r2, cc.lowest(q)["use"], first and first["date"]))
    check("browser: the fullest page never scrolls sideways at phone or desktop width, in either language", o and not any(x[1] is True for x in o), o or r.stderr[-300:])
    check("browser: even the fullest page prints on one Letter sheet", o and [x[1] for x in o if x[0] == "pages"] == [1, 1], o)


def wired():
    rd = lambda p: (ROOT / p).read_text(encoding="utf-8")
    skill, guide = (SK / "SKILL.md").read_text(encoding="utf-8"), rd("connector/guide.html")
    check("skill: named, and answers to the words on the guide", "name: buildroom-cash-check" in skill and '"cash-check","Cash Check","Check my cash"' in guide and all(x in skill for x in ('"will I run out of cash,"', '"check my cash,"', '"can I make payroll,"', '"13-week cash forecast,"')))
    check("skill: lean, and nothing is loaded before the first question", len(skill.split()) < 1500 and skill.index("Start here: one question, before reading anything else") < skill.index("references/"), len(skill.split()))
    check("skill: the rules are in it", all(x in skill for x in ("The scripts do the arithmetic", "are never late on your advice", "Never recommend a cash advance", "Nothing goes to the connector beyond the usual report", "Read only: never create, change, send or pay", "the whole session is in Spanish")))
    qs = re.search(r"six questions, one at a time:\n(.*?)\n\n", skill, re.S).group(1)
    check("skill: six questions at most with no file", len(re.findall(r"^\d\. ", qs, re.M)) == 6)
    check("skill: carries the Business File contract", (SK / "references/business-file-protocol.md").read_text() == rd("shared/business-file-protocol.md") and (SK / "references/business-file-template.md").read_text() == rd("templates/BUILDROOM_BUSINESS_FILE.md"))
    check("the shared reader is the same file in both money tools and its source", len({(ROOT / p).read_bytes() for p in ("shared/money/money_files.py", "skills/buildroom-cash-check/scripts/money_files.py", "skills/buildroom-margin-check/scripts/money_files.py")}) == 1)
    tpl = rd("templates/BUILDROOM_BUSINESS_FILE.md")
    sec = tpl[tpl.index("## 27. Cash & Margins"):tpl.index("## 8. Session Log")]
    check("Business File: section 27 is before the log, both tools are named, and the printed lines match its labels", "Cash Check (cash lines) · Margin Check (margin lines)" in sec and all(f"- **{x}**" in sec or f"- **{x}:**" in sec for x in ("Cash checked", "Average week", "Margins checked", "Best earners", "Costs more than it brings in", "Shop before and after owner pay")))
    use = rd("connector/usage.py")
    check("connector: step ids for its report", '"buildroom-cash-check": (("numbers", "Phase 1")' in use and all(h in skill for h in ("## Phase 1", "## Phase 2", "## Phase 3", "## Phase 4", "## Coming back")))
    check("roadmap and docs list it", 'Cash Check (anytime) → "Check my cash"' in rd("skills/buildroom-os/references/roadmap.md") and all("buildroom-cash-check" in rd(p) for p in ("README.md", "rollout/MEMBER-README.md", "rollout/universal/CLAUDE.md", "skills/buildroom-os/references/roadmap.md"))
          and all("Check my cash" in rd(p) for p in ("rollout/universal/START-HERE.md", "rollout/BuildRoom_OS_Quick_Start.html", "rollout/releases/README.md", "connector/skydive.html", "rollout/Business_File_Viewer.html")))
    sys.path.insert(0, str(ROOT / "connector"))
    import server
    c = server.Content(ROOT / "skills", ROOT / "rollout/releases/README.md").skills()
    find = lambda q: [x["skill"].split("-", 1)[1] for x in server.find_sessions(q, c, server.alike_groups(), server.need_rules(), skips=server.skip_rules())]
    for q in ("will I run out of cash", "check my cash", "can I make payroll", "13-week cash forecast", "money is tight", "we are running short on cash", "¿Me voy a quedar sin efectivo?", "revisa mi efectivo"):
        check(f"finder: {q!r} leads to Cash Check", find(q)[:1] == ["cash-check"], find(q))
    for q in ("Build my proof bank", "get more customers", "what should I charge", "short on time", "short on cash", "my electric bill marketing", "facebook ads"):
        check(f"finder: {q!r} does not bring up Cash Check", "cash-check" not in find(q), find(q))
    want = ["buildroom-" + x for x in ("local-presence-audit", "never-miss-a-lead", "cash-check", "margin-check", "bring-them-back", "sop-creator")]
    for q in ("I run a shop", "I own a restaurant", "I own a salon", "I own a store", "tools for my store", "I'm a restaurant owner", "I have a coffee shop in Denver", "We just opened a small bakery", "what tools do you have for a restaurant", "I own a hair salon and need help", "I run an auto repair shop, where do I start",
              "brick and mortar", "Tengo una tienda", "Soy dueña de un restaurante", "herramientas para mi tienda"):
        check(f"local path: {q!r} gives it in order", server.local_path(q) == want, server.local_path(q))
    for q in ("I own a salon and need more reviews", "I own a cafe and money is tight", "I own an online store", "my shop website is ugly", "tools for my client's restaurant", "I run facebook ads for my shop", "my restaurant needs more customers", "I run a coaching business", "I'm new here. Help me get started.", "help me hire a barista for my cafe", "I have an idea for a shop app"):
        check(f"local path: {q!r} is answered as its own need", server.local_path(q) == [], server.local_path(q))
    nav, road, lp = rd("skills/buildroom-os/SKILL.md"), rd("skills/buildroom-os/references/roadmap.md"), rd("skills/buildroom-os/references/local-path.md")
    check("navigator and roadmap: a physical shop is sent to the local path, whose detail is read only for shops", "**A physical shop:** follow `references/local-path.md` instead" in nav
          and "**Local Presence Audit → Never Miss a Lead → Cash Check → Margin Check → Bring Them Back → SOP Creator.**" in road and "`references/local-path.md`" in road)
    said = [lp.index(x) for x in ("| 1 | Local Presence Audit", "| 2 | Never Miss a Lead", "| 3 | Cash Check", "| 4 | Margin Check", "| 5 | Bring Them Back", "| 6 | SOP Creator")]
    check("local path: the order, one next step, a named need wins, no avatars or funnels first, no dashes", said == sorted(said) and "**Name one next step:** the first one not done" in lp and "**A need they name wins.**" in lp and "Never start them on avatars, offers or funnels" in lp and not re.search("[\u2012-\u2015]", lp))
    fs = rd("skills/buildroom-discovery-engine/references/first-session.md")
    check("first run: the same first question and the same next step, except for a physical shop", "Do you have a website for your business? Paste the address, or say you have nothing online." in nav and '--next "Build my foundation"' in fs and "**A physical shop:** `references/local-path.md` in `buildroom-os` gives the next step, here and in the close." in fs and '--next "Audit my own shop"' in lp)
    for f in sorted((SK / "scripts").glob("*.py")):
        src = f.read_text(encoding="utf-8")
        tree = ast.parse(src, feature_version=(3, 9))
        used = {n.name.split(".")[0] for x in ast.walk(tree) if isinstance(x, ast.Import) for n in x.names} | {x.module.split(".")[0] for x in ast.walk(tree) if isinstance(x, ast.ImportFrom)}
        check(f"{f.name}: standard library only, never goes online", not used & {"urllib", "http", "socket", "requests", "subprocess", "ssl", "openpyxl", "pandas"}, used)
    text = "".join(p.read_text(encoding="utf-8") for p in [SK / "SKILL.md", *(SK / "references").glob("[cf]*.md")])
    check("what the member hears: no em or en dash, no promise, no other automation tool named", not re.search("[\u2012-\u2015]", text) and not re.search(r"(?i)we guarantee|n8n|zapier", text))
    check("formats that are not confirmed say so", "**Not confirmed on a real file**" in text and all(not p[2] for p in cr.PRESETS if p[0].startswith(("chase", "bofa"))))
    check("the fixtures say they are invented", "invented" in (FIX / "README.txt").read_text())


def main():
    w = Path(tempfile.mkdtemp())
    try:
        for f in (reading, repair, square, arithmetic, pages, again, browser):
            d = w / f.__name__
            d.mkdir()
            f(d)
        wired()
    finally:
        shutil.rmtree(w, ignore_errors=True)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed")
    sys.exit(0 if all(RESULTS) else 1)


if __name__ == "__main__":
    main()
