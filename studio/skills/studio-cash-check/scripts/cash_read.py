#!/usr/bin/env python3
"""Cash Check, the reading half: bank, card, Square and QuickBooks exports in, a short list of weekly numbers and bills out.

Used by cash_check.py ("cash_check.py read FILE ..."). Raw transactions are held in memory while it runs and never saved.
What is saved in CashCheck/cash.json: weekly averages, regular bills by payee, dates and totals. Standard library only.
"""
import hashlib, re
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

import money_files as mf
from money_files import cell, col, day, day_first, dollars, mask, money, norm, payee

# ------------------------------------------------------------------------------------------------ what each file is
# confirmed: the column names were seen in a real or anonymized export. Everything else waits for the owner's yes.
PRESETS = [
    # (id, what to call it, confirmed, header names that identify it, "bank" or "card")
    ("chase-checking", "Chase checking", False, {"details", "posting date", "description", "amount", "type", "balance"}, "bank"),
    ("chase-card", "Chase card", False, {"transaction date", "post date", "description", "category", "type", "amount"}, "card"),
    ("bofa-checking", "Bank of America checking", False, {"date", "description", "amount", "running bal"}, "bank"),
    ("bofa-card", "Bank of America card", False, {"posted date", "reference number", "payee", "address", "amount"}, "card"),
    ("capital-one-card", "Capital One card", True, {"transaction date", "posted date", "card no", "description", "category", "debit", "credit"}, "card"),
    ("capital-one-360", "Capital One 360", True, {"account number", "transaction description", "transaction date", "transaction type", "transaction amount", "balance"}, "bank"),
]
DATE = ("posting date", "posted date", "post date", "date posted", "date", "transaction date", "trans date", "process date", "effective date")
DESC = ("description", "transaction description", "payee", "name", "extended description", "merchant", "memo", "details", "transaction")
AMOUNT = ("amount", "transaction amount", "amt", "net amount", "amount usd")
OUT = ("debit", "debits", "withdrawal", "withdrawals", "amount debit", "debit amount", "money out", "withdrawals debits", "paid out", "charges")
IN = ("credit", "credits", "deposit", "deposits", "amount credit", "credit amount", "money in", "deposits credits", "paid in")
TYPE = ("transaction type", "debit credit", "credit debit", "dr cr", "cr dr", "type", "details")
BAL = ("balance", "running bal", "running balance", "account balance", "available balance", "ledger balance")
DR = re.compile(r"(?i)\b(debit|withdrawal|dr|dslip_out|check|payment|purchase|fee|sale|charge)\b")
CR = re.compile(r"(?i)\b(credit|deposit|cr|dslip|refund|return|interest|payroll credit)\b")

KINDS = [  # the first match wins; these are guesses the owner confirms, never facts
    ("sales tax", re.compile(r"(?i)sales ?(and use )?tax|dep(t|artment)?\.? of rev|\bcdtfa\b|comptroller|taxation|tax ?& ?fee|\bdor\b|revenue dep")),
    ("payroll tax", re.compile(r"(?i)\beftps\b|usataxpymt|\birs\b|payroll tax|withholding|\bfutas?\b|\bsuta\b|unemployment tax|tax ?(pmt|svc).{0,12}(payroll|adp|gusto)|(payroll|adp|gusto).{0,12}tax")),
    ("payroll", re.compile(r"(?i)payroll|\bgusto\b|\badp\b|paychex|\bwages\b|\bpaycom\b|\bsurepay\b|direct dep.{0,8}employee")),
    ("rent", re.compile(r"(?i)\brent\b|\blease\b|landlord|propert(y|ies)|realty|\bplaza\b")),
    ("advance", re.compile(r"(?i)\badvance\b|funding\b|\bfunder\b|merchant cash|\bmca\b|daily (ach|pull)|capital (funding|advance|group|partners|llc)|\bkapitus\b|credibly|rapid ?finance|ondeck|fundbox|bluevine")),
    ("card", re.compile(r"(?i)(credit c(a)?rd|card ?builder|\bcrd\b|\bcard\b).{0,20}(pay|pmt|epay|autopay)|(payment|pmt|epay|autopay).{0,20}(credit c(a)?rd|\bcard\b)|\bamex epayment\b|american express.{0,12}pm|capital one.{0,16}(pmt|pymt|payment)|discover.{0,8}(pay|e-?pay)")),
    ("loan", re.compile(r"(?i)\bloans?\b|\bsba\b|note payment|equipment fin|auto pay(ment)? .{0,8}(ford|toyota|gm)")),
    ("insurance", re.compile(r"(?i)insur|\bgeico\b|state farm|hartford|progressive|nationwide|allstate|workers.? comp")),
    ("utilities", re.compile(r"(?i)electric|\bpower\b|energy|\bgas co|water|sewer|internet|comcast|xfinity|verizon|at&t|t-mobile|spectrum|utilit|waste|trash")),
    ("owner", re.compile(r"(?i)owner|\bdraw\b|to personal|distribution\b")),
    ("person", re.compile(r"(?i)\bzelle\b|\bvenmo\b|cash ?app\b")),     # staff, a supplier or the owner: only the owner knows, so it is asked
]
PROCESSOR = re.compile(r"(?i)\bsq\b|square ?(inc|up)?|stripe|shopify|clover|toast|worldpay|fiserv|first data|bankcard|merchant (dep|serv|bnkcd|bankcd)|heartland|elavon|tsys|paypal|doordash|uber ?eats|grubhub|cash deposit|atm (cash )?deposit|mobile deposit|remote deposit|branch deposit|counter deposit|^deposit\b|lightspeed|booksy|vagaro|fresha|mindbody|card deposit|settlement|batch")
TRANSFER = re.compile(r"(?i)\btransfers?\b|\bxfer\b|\btrf\b|\bto (savings|checking|sav|chk)\b|\bfrom (savings|checking|sav|chk)\b|between accounts")
NOT_SALES = re.compile(r"(?i)\bloan\b|advance|funding|proceeds|owner|contribution|refund|interest (paid|earned|payment)|tax ref|insurance|rebate|return of")
CARD_PAID = re.compile(r"(?i)payment.{0,14}thank|autopay|auto ?pay|online payment|mobile payment|epayment|payment received|^payment\b|capital one.{0,10}pymt")


class Need(Exception):
    """Something only the owner can settle before this file is used."""


def signature(names, width):
    return hashlib.sha256(("|".join(names) + f"#{width}").encode()).hexdigest()[:12]


def spot(name, rows):
    """What one tab is: a dict with kind, label, confirmed, start (first data row), names and roles."""
    h = mf.header(rows, [["event type", "net total", "deposit date"], ["transaction id", "net total", "total collected"]])
    if h:
        return {"kind": "square", "label": "Square transactions", "confirmed": True, "start": h[0] + 1, "names": h[1]}
    h = mf.header(rows, [["current", "1 30", "31 60", "61 90", "total"]])
    if h:
        title = " ".join(norm(c) for r in rows[:h[0]] for c in r)
        who = "ap" if "vendor" in h[1] or re.search(r"a p aging|payable|vendor", title) else "ar" if "customer" in h[1] or re.search(r"a r aging|receivable|customer", title) else None
        if who:
            return {"kind": who + "-aging", "label": f"QuickBooks {'A/P' if who == 'ap' else 'A/R'} aging", "confirmed": True, "start": h[0] + 1, "names": h[1]}
    for i, r in enumerate(rows[:mf.SCAN]):
        n = [norm(c) for c in r]
        if n and ("distribution account" in n or (n[0] == "" and "total" in n)) and re.search(r"profit and loss|income statement", " ".join(norm(c) for x in rows[:i + 1] for c in x)):
            return {"kind": "pnl", "label": "QuickBooks profit and loss", "confirmed": True, "start": i + 1, "names": n}
    for i, r in enumerate(rows[:mf.SCAN]):
        names = [norm(c) for c in r]
        have = set(names)
        for pid, label, ok, must, kind in PRESETS:
            if must <= have:
                return bankish(pid, label, ok, kind, i + 1, names, len(r))
    for i, r in enumerate(rows[:mf.SCAN]):
        names = [norm(c) for c in r]
        if col(names, *DATE) is not None and (col(names, *AMOUNT) is not None or (col(names, *OUT) is not None and col(names, *IN) is not None)):
            kind = "card" if any(x in names for x in ("card no", "card number", "card builder", "cardholder")) or (col(names, *BAL) is None and "category" in names) else "bank"
            return bankish("other", "a " + kind + " export", False, kind, i + 1, names, len(r))
    # No header at all: Wells Fargo writes date, amount, *, check number, description
    first = next((i for i, r in enumerate(rows[:mf.SCAN]) if len(r) >= 3 and day(cell(r, 0)) and money(cell(r, 1)) is not None), None)
    if first is not None and len(rows[first]) == 5 and cell(rows[first], 2) in ("*", ""):
        return bankish("wells-fargo", "Wells Fargo (no header row)", False, "bank", first, [], 5, {"date": 0, "amount": 1, "desc": 4})
    if first is not None:
        w = len(rows[first])
        text = max(range(w), key=lambda c: sum(len(re.sub(r"[^A-Za-z]", "", cell(r, c))) for r in rows[first:first + 20]))
        return bankish("no-header", "an export with no header row", False, "bank", first, [], w, {"date": 0, "amount": 1, "desc": text})
    return None


def bankish(pid, label, ok, kind, start, names, width, roles=None):
    if roles is None:
        roles = {"date": col(names, *DATE), "desc": col(names, *DESC), "amount": col(names, *AMOUNT), "out": col(names, *OUT), "in": col(names, *IN),
                 "type": col(names, *TYPE), "balance": col(names, *BAL)}
        if pid == "chase-checking":
            roles["type"] = names.index("details")
        if roles["amount"] is not None:
            roles["out"] = roles["in"] = None
        if roles["type"] is not None and roles["type"] == roles["desc"]:
            roles["type"] = None
    return {"kind": kind, "label": label, "preset": pid, "confirmed": ok, "start": start, "names": names, "roles": roles, "sig": signature(names, width)}


# ------------------------------------------------------------------------------------------------ bank and card rows
def bank_rows(rows, f, flip=None):
    """Signed rows [(date, cents, text)] seen from the owner's side: money in is plus. Also what was left out, and how the
    direction was settled. Raises Need when the direction cannot be known from the file."""
    r = f["roles"]
    body = rows[f["start"]:]
    df = day_first([cell(x, r["date"]) for x in body])
    out, skipped, bal, words = [], Counter(), [], []
    for x in body:
        if not any(str(c).strip() for c in x):
            continue
        text = cell(x, r["desc"])
        joined = " ".join(str(c) for c in x)
        d = day(cell(x, r["date"]), df)
        if mf.TOTAL_ROW.search(text) or (d is None and mf.TOTAL_ROW.search(joined)):
            skipped["totals and balance lines"] += 1
            continue
        if d is None:
            skipped["lines with no date"] += 1
            continue
        if r["amount"] is not None:
            a = money(cell(x, r["amount"]))
        else:
            o, i = money(cell(x, r["out"])), money(cell(x, r["in"]))
            a = None if o is None and i is None else (abs(i) if i else 0) - (abs(o) if o else 0) if not (i and i < 0) else i
            if o is not None and o < 0 and not i:
                a = o if f["kind"] == "bank" else -o   # already signed in the money-out column
        if a is None:
            skipped["lines with no amount" if not cell(x, r["amount"] if r["amount"] is not None else r["out"]) else "amounts that could not be read"] += 1
            continue
        out.append([d, a, text])
        bal.append(money(cell(x, r["balance"])) if r.get("balance") is not None else None)
        words.append(cell(x, r["type"]) if r.get("type") is not None else "")
    if not out:
        raise Need("no line with a date and an amount was found")
    how = "separate money-out and money-in columns" if r["amount"] is None else "plus and minus signs"
    asked = False
    if r["amount"] is not None and all(x[1] >= 0 for x in out) and len(out) > 1:
        # nothing is negative: the direction is in the type column, or it is a card file that lists purchases as plus
        known = [(-1 if DR.search(w) and not re.search(r"(?i)\bcredit\b|\bdeposit\b", w) else 1 if CR.search(w) else 0) for w in words]
        if words and sum(1 for k in known if k) >= 0.9 * len(known) and len(set(known)) >= 1 and any(words):
            for x, k in zip(out, known):
                x[1] *= k or -1
            how = "the type column (the amounts carry no sign)"
        elif f["kind"] == "card":
            for x in out:
                x[1] = x[1] if CARD_PAID.search(x[2]) else -x[1]
            how = "purchases listed as plain amounts"
        else:
            asked = True
    elif f["kind"] == "card" and r["amount"] is not None:
        buys = [x for x in out if not CARD_PAID.search(x[2])]
        if buys and sum(1 for x in buys if x[1] > 0) > len(buys) / 2:
            for x in out:
                x[1] = -x[1]
            how = "purchases listed as plus, turned around"
        else:
            how = "purchases listed as minus"
    proof = check_balance([x[1] for x in out], bal) if f["kind"] == "bank" else None
    if proof and proof[0] < 0:
        for x in out:
            x[1] = -x[1]
        how += ", turned around to match the running balance"
        proof = (1, proof[1], proof[2])
    if proof:
        asked = False
    if flip:
        for x in out:
            x[1] = -x[1]
        how, asked = "turned around because the owner said so", False
    seen = []
    if proof:   # [(date, balance after it, amount)] from oldest to newest, so the balance on any day can be read off
        seen = [(x[0], b, x[1]) for x, b in zip(out, bal) if b is not None]
        if proof[1] == "newest first":
            seen.reverse()
    return {"rows": [tuple(x) for x in out], "skipped": skipped, "how": how, "proof": proof, "ask_direction": asked, "balances": seen}


def check_balance(amounts, bal):
    """(+1 or -1, the file's order, share of lines that agree) when the running balance proves which way money moved."""
    pairs = [(i, i + 1) for i in range(len(amounts) - 1) if bal[i] is not None and bal[i + 1] is not None]
    if len(pairs) < 3:
        return None
    best = None
    for order in ("newest first", "oldest first"):
        for sign in (1, -1):
            hit = sum(1 for a, b in pairs if (bal[a] - bal[b] == sign * amounts[a] if order == "newest first" else bal[b] - bal[a] == sign * amounts[b]))
            if best is None or hit > best[0]:
                best = (hit, sign, order)
    return (best[1], best[2], best[0] / len(pairs)) if best[0] >= 0.8 * len(pairs) else None


def three(rows):
    """Three lines to show the owner: the largest money in, the largest money out, and one ordinary line. Masked."""
    pick = []
    for x in (max(rows, key=lambda r: r[1]), min(rows, key=lambda r: r[1]), rows[len(rows) // 2], *rows):
        if x not in pick:
            pick.append(x)
        if len(pick) == 3:
            break
    return [f"{mf.say_date(d)}: {'money IN ' if a >= 0 else 'money OUT'} {dollars(abs(a), True)}  {mask(t, 44)}" for d, a, t in pick]


# ------------------------------------------------------------------------------------------------ putting files together
def drop_overlap(files):
    """Two downloads of the same account that cover the same days: keep each line once. Lines that repeat inside one file
    are real (two coffees, two identical bills) and are kept."""
    notes = []
    for i, b in enumerate(files):
        for a in files[:i]:
            if a["kind"] != b["kind"] or a["f"].get("sig") != b["f"].get("sig") or not a["rows"] or not b["rows"]:
                continue
            lo = max(min(r[0] for r in a["rows"]), min(r[0] for r in b["rows"]))
            hi = min(max(r[0] for r in a["rows"]), max(r[0] for r in b["rows"]))
            if lo > hi:
                continue
            key = lambda r: (r[0], r[1], norm(r[2]))
            ca, cb = (Counter(key(r) for r in x["rows"] if lo <= r[0] <= hi) for x in (a, b))
            both = ca & cb
            if sum(both.values()) >= 0.8 * min(sum(ca.values()), sum(cb.values())) and sum(both.values()) >= 1:
                left, keep = Counter(both), []
                for r in b["rows"]:
                    if left[key(r)] > 0:
                        left[key(r)] -= 1
                    else:
                        keep.append(r)
                b["rows"] = keep
                b["account"] = a["account"]
                notes.append(f"{b['name']} and {a['name']} cover some of the same days: {sum(both.values())} repeated lines counted once")
    # two downloads of one account that follow each other: the later one opens at the balance the earlier one closed on
    for b in files:
        for a in files:
            if a is not b and a["f"].get("sig") == b["f"].get("sig") and a["balances"] and b["balances"] and a["account"] != b["account"] and a["last"] <= b["first"]:
                d, bal, amt = b["balances"][0]
                if bal - amt == a["balances"][-1][1]:
                    old = b["account"]
                    for f in files:
                        f["account"] = a["account"] if f["account"] == old else f["account"]
    return notes


def balance_on(files, end):
    """What was in the bank at the end of a day, every account given together: (cents or None, why it is not known)."""
    accounts = defaultdict(list)
    for f in files:
        accounts[f["account"]].append(f)
    sigs = Counter(fs[0]["f"]["sig"] for fs in accounts.values())
    if any(n > 1 for n in sigs.values()):
        return None, "two files look like the same kind of account, and I cannot tell whether they are one account or two"
    total = 0
    for fs in accounts.values():
        seen = [(f["last"], x) for f in sorted(fs, key=lambda f: f["last"]) for x in f["balances"]]
        upto = [x for _, x in seen if x[0] <= end]
        if upto:
            total += upto[-1][1]
        elif seen:
            total += seen[0][1][1] - seen[0][1][2]
        else:
            return None, "not every file has a running balance"
    return total, ""


def drop_transfers(files):
    """Money moved between two of the owner's own accounts is neither a sale nor a bill. Returns notes, and lines that look
    like a transfer to an account that was not given."""
    notes, single = [], []
    flat = [(fi, ri, r) for fi, f in enumerate(files) for ri, r in enumerate(f["rows"])]
    gone, by_amount = set(), defaultdict(list)
    for x in flat:
        by_amount[x[2][1]].append(x)
    for fi, ri, r in flat:
        if (fi, ri) in gone or r[1] >= 0:
            continue
        for fj, rj, s in by_amount[-r[1]]:
            if fj == fi or (fj, rj) in gone or abs((s[0] - r[0]).days) > 4:
                continue
            card_paid = files[fj]["kind"] == "card" and (CARD_PAID.search(s[2]) or guess(r[2]) == "card")
            if card_paid:
                gone.add((fj, rj))          # the payment stays as a bill in the bank file; the card file's copy goes
                break
            if TRANSFER.search(r[2]) or TRANSFER.search(s[2]):
                gone |= {(fi, ri), (fj, rj)}
                break
    moved = len(gone)
    if moved:
        notes.append(f"{moved} lines were transfers or card payments between your own accounts, so they are not counted twice")
    for fi, f in enumerate(files):
        keep = []
        for ri, r in enumerate(f["rows"]):
            if (fi, ri) in gone:
                continue
            if f["kind"] == "bank" and TRANSFER.search(r[2]) and not guess(r[2]) in ("rent", "payroll", "owner") and not PROCESSOR.search(r[2]):
                single.append(r)
                continue
            keep.append(r)
        f["rows"] = keep
    return notes, single


def guess(text):
    return next((k for k, rx in KINDS if rx.search(text)), None)


def rhythm(dates):
    """How often a payee is paid, from its dates, or None."""
    ds = sorted(set(dates))
    if len(ds) < 2:
        return None
    gaps = [(b - a).days for a, b in zip(ds, ds[1:])]
    share = lambda lo, hi: sum(1 for g in gaps if lo <= g <= hi) / len(gaps)
    if len(ds) >= 6 and all(d.weekday() < 5 for d in ds) and share(1, 4) >= 0.9 and sum(gaps) / len(gaps) < 2:
        return "weekday"
    if share(6, 8) >= 0.7:
        return "week"
    if share(13, 15) >= 0.7 and not (len(gaps) >= 3 and len({d.day for d in ds}) <= 3):
        return "2 weeks"
    if len(ds) >= 3 and share(12, 18) >= 0.8:
        return "twice a month"
    if share(26, 35) >= 0.7:
        return "month"
    if share(80, 100) >= 0.7:
        return "quarter"
    return None


def step(d, every, anchor=None):
    """The next date after d for a bill paid this often."""
    if every == "weekday":
        d += timedelta(days=1)
        while d.weekday() > 4:
            d += timedelta(days=1)
        return d
    if every in ("week", "2 weeks"):
        return d + timedelta(days=7 if every == "week" else 14)
    if every == "twice a month":
        a = sorted({anchor or d.day, (anchor or d.day) + 15 if (anchor or d.day) <= 15 else (anchor or d.day) - 15})
        for m in (0, 1):
            for x in a:
                n = put_day(d.year, d.month + m, x)
                if n > d:
                    return n
    n = {"month": 1, "quarter": 3, "year": 12}.get(every)
    return put_day(d.year, d.month + n, anchor or d.day) if n else None


def put_day(y, m, d):
    y, m = y + (m - 1) // 12, (m - 1) % 12 + 1
    last = (date(y + m // 12, m % 12 + 1, 1) - timedelta(days=1)).day
    return date(y, m, min(d, last))


def bills_from(rows, end, one_time=()):
    """Regular payments found in the bank rows, and what is left: everyday spending. rows are money out only."""
    groups = defaultdict(list)
    for r in rows:
        k = guess(r[2])
        # a tax, payroll or rent payment groups by what it is; everything else by who it is paid to
        groups[(k or "other", payee(r[2]))].append(r)
    bills, rest, once = [], [], []
    for (kind, who), rs in groups.items():
        rs.sort()
        amts = sorted(-r[1] for r in rs)
        mid = amts[len(amts) // 2]
        every = rhythm([r[0] for r in rs])
        steady = sum(1 for a in amts if abs(a - mid) <= max(0.35 * mid, 1500)) >= 0.7 * len(amts)
        if every and (steady or kind not in ("other", "owner")) and (len(rs) >= 3 or kind != "other" or (every in ("month", "quarter") and abs(amts[0] - amts[-1]) <= 0.05 * mid)):
            last = rs[-1][0]
            nxt = step(last, every, max(r[0].day for r in rs) if every == "month" and last.day >= 28 else None)
            while nxt <= end:
                nxt = step(nxt, every)
            per_day = defaultdict(int)
            for r in rs:
                per_day[r[0]] -= r[1]
            last3 = list(per_day.values())[-3:]
            amount = round(sum(last3) / len(last3))
            varies = max(per_day.values()) - min(per_day.values()) > 0.1 * amount
            gone = (end - last).days > {"weekday": 7, "week": 16, "2 weeks": 30, "twice a month": 36, "month": 64, "quarter": 190}[every]
            if gone:
                once.append({"name": who, "kind": kind, "amount": amount, "date": last, "why": "it stopped"})
                continue
            bills.append({"name": who, "kind": kind, "amount": amount, "every": every, "next": nxt, "seen": len(per_day), "varies": varies})
        elif kind not in ("other", "owner", "utilities", "person"):
            for r in rs:
                once.append({"name": who, "kind": kind, "amount": -r[1], "date": r[0], "why": "seen once" if len(rs) == 1 else "no steady rhythm"})
        else:
            rest += rs
    keep, big = [], []
    total = sum(-r[1] for r in rest)
    for r in rest:
        if (r[0], -r[1]) in one_time:
            continue
        (big if -r[1] > 50000 and -r[1] > 0.2 * total else keep).append(r)
    return bills, keep + big, big, once


# ------------------------------------------------------------------------------------------------ Square, QuickBooks
def square_rows(rows, f):
    n = f["names"]
    c = {k: col(n, *v) for k, v in {"date": ("date",), "net": ("net total",), "dep": ("deposit date",), "gross": ("gross sales",), "netsales": ("net sales",),
                                     "tax": ("tax",), "tip": ("tip",), "fees": ("fees",), "collected": ("total collected",), "status": ("transaction status",), "cash": ("cash",), "event": ("event type",)}.items()}
    out = {"deposits": defaultdict(int), "waiting": 0, "sales": 0, "tax": 0, "tips": 0, "fees": 0, "gross_card": 0, "refunds": 0, "cash": 0, "rows": 0, "days": [], "skipped": Counter()}
    df = day_first([cell(r, c["date"]) for r in rows[f["start"]:]])
    taxed = defaultdict(int)
    for r in rows[f["start"]:]:
        d = day(cell(r, c["date"]), df)
        if not d:
            if any(str(x).strip() for x in r):
                out["skipped"]["lines with no date"] += 1
            continue
        if re.search(r"(?i)fail|void|cancel", cell(r, c["status"])):
            out["skipped"]["voided or failed"] += 1
            continue
        g = lambda k: money(cell(r, c[k])) or 0
        out["rows"] += 1
        out["days"].append(d)
        out["sales"] += g("netsales")
        out["tax"] += g("tax")
        taxed[d] += g("tax")
        out["tips"] += g("tip")
        out["fees"] += abs(g("fees")) if g("fees") < 0 else -g("fees")
        out["cash"] += g("cash")
        if re.search(r"(?i)refund", cell(r, c["event"])):
            out["refunds"] += 1
        if g("cash") and g("cash") == g("collected"):
            continue        # cash in the drawer is not a Square deposit
        out["gross_card"] += g("collected") - g("cash")
        dep = day(cell(r, c["dep"]), df)
        if dep:
            out["deposits"][dep] += g("net") - g("cash")
        else:
            out["waiting"] += g("net") - g("cash")
    out["tax_by_day"] = taxed
    return out


def aging(rows, f):
    n = f["names"]
    t = {k: col(n, *v) for k, v in {"current": ("current",), "a": ("1 30",), "b": ("31 60",), "c": ("61 90",), "d": ("91 and over", "91 and up", "over 90", "90"), "total": ("total",)}.items()}
    who = next((i for i, x in enumerate(n) if x in ("customer", "vendor", "")), 0)
    s, lines, credits = Counter(), 0, 0
    for r in rows[f["start"]:]:
        if not cell(r, who) or mf.TOTAL_ROW.search(cell(r, who)):
            continue
        v = money(cell(r, t["total"]))
        if v is None:
            continue
        lines += 1
        if v < 0:
            credits += 1
        for k, i in t.items():
            s[k] += money(cell(r, i)) or 0
    return {"total": s["total"], "over_30": s["b"] + s["c"] + s["d"], "lines": lines, "credits": credits}


def pnl(rows, f):
    n = f["names"]
    months = [(i, m) for i, x in enumerate(n) for m in [re.fullmatch(r"([a-z]{3})[a-z]* (\d{4})(?: .*)?", x)] if m and m[1] in mf.MON]
    tot = col(n, "total") if col(n, "total") is not None else len(n) - 1
    section, lines, income = "", [], None
    for r in rows[f["start"]:]:
        name = cell(r, 0)
        v = money(cell(r, tot))
        low = norm(name)
        if low in ("income", "cost of goods sold", "expenses", "other income", "other expenses") and v is None:
            section = low
            continue
        if low in ("total for income", "total income"):
            income = v
        if re.match(r"(?i)total|gross profit|net ", name.strip()) or v is None:
            continue
        if section in ("cost of goods sold", "expenses"):
            lines.append({"name": name.strip(), "month": round(v / max(1, len(months))), "months": sum(1 for i, _ in months if (money(cell(r, i)) or 0) != 0) or 1, "section": section})
    return {"months": len(months) or 1, "income_month": round(income / max(1, len(months))) if income is not None else None, "lines": lines}


def one_time_arg(s):
    m = re.fullmatch(r"(\d{4}-\d\d-\d\d):([\d.,]+)", s)
    if not m or money(m[2]) is None or not day(m[1]):
        raise SystemExit("--one-time is DATE:AMOUNT, for example 2026-11-12:4800")
    return (day(m[1]), money(m[2]))


# ------------------------------------------------------------------------------------------------ the whole read
def read(paths, saved, yes=False, flip=(), cards=(), banks=(), columns=None, one_time=()):
    """(result, lines to print, files waiting for a yes). saved is the mapping kept in CashCheck/columns.json."""
    files, say, wait = [], [], []
    sq, ar, ap, pl = None, None, None, None
    for p in paths:
        name = Path(p).name
        try:
            tabs = mf.tables(p)
        except mf.Unreadable as e:
            say.append(f"FIX file: {name} was not read: {e}.")
            continue
        found = [(tab, rows, f) for tab, rows in tabs for f in [spot(tab, rows)] if f]
        if columns and columns.get(name):
            tab, rows = tabs[0]
            roles = {k: columns[name].get(k) for k in ("date", "desc", "amount", "out", "in", "type", "balance")}
            start = next((i for i, r in enumerate(rows) if day(cell(r, roles["date"]))), 0)
            nm = [norm(c) for c in rows[start - 1]] if start else []
            found = [(tab, rows, bankish("other", "an export", False, "bank", start, nm, len(rows[start]), roles))]
        if not found:
            say.append(f"FIX file: {name} has no columns this tool knows. Its first line reads: {', '.join(mask(c, 24) for c in tabs[0][1][0][:10])}. "
                       "Ask the owner which column is the date, the description and the amount, then run again with --columns.")
            continue
        for tab, rows, f in found:
            if f["kind"] == "square":
                x = square_rows(rows, f)
                if x["days"]:
                    sq = x
                    say.append(f"{name}: Square transactions, {x['rows']} lines, {mf.say_date(min(x['days']))} to {mf.say_date(max(x['days']), year=True)}. "
                               f"Net sales {dollars(x['sales'])}, sales tax collected {dollars(x['tax'])}, tips {dollars(x['tips'])}, card fees {dollars(abs(x['fees']))}, {x['refunds']} refunds."
                               + (f" {dollars(x['waiting'])} had not reached the bank yet." if x["waiting"] else ""))
                continue
            if f["kind"] == "ar-aging":
                ar = aging(rows, f)
                say.append(f"{name}: {f['label']}. Customers owe {dollars(ar['total'])}, {dollars(ar['over_30'])} of it more than 30 days late." + (f" {ar['credits']} customer(s) have a credit with you." if ar["credits"] else ""))
                continue
            if f["kind"] == "ap-aging":
                ap = aging(rows, f)
                say.append(f"{name}: {f['label']}. You owe vendors {dollars(ap['total'])}, {dollars(ap['over_30'])} of it more than 30 days late. It has no due dates: ask the owner when the big ones are due.")
                continue
            if f["kind"] == "pnl":
                pl = pnl(rows, f)
                say.append(f"{name}: {f['label']}, {pl['months']} month(s)." + (f" Income about {dollars(pl['income_month'])} a month." if pl["income_month"] else ""))
                continue
            keep = saved.get(f["sig"], {})
            if name in cards or (keep.get("kind") == "card" and name not in banks):
                f["kind"] = "card"
            if name in banks:
                f["kind"] = "bank"
            fl = name in flip or bool(keep.get("flip"))
            try:
                got = bank_rows(rows, f, fl)
            except Need as e:
                say.append(f"FIX file: {name}: {e}.")
                continue
            ds = [r[0] for r in got["rows"]]
            say.append(f"{name}: {f['label']}, {len(got['rows'])} lines, {mf.say_date(min(ds))} to {mf.say_date(max(ds), year=True)}. In {dollars(sum(r[1] for r in got['rows'] if r[1] > 0))}, out {dollars(-sum(r[1] for r in got['rows'] if r[1] < 0))}."
                       + (" Left out: " + ", ".join(f"{k} ({n})" for k, n in got["skipped"].items()) + "." if got["skipped"] else ""))
            say.append(f"  Direction: {got['how']}." + (f" The running balance agrees on {got['proof'][2]:.0%} of lines." if got["proof"] else " There is no running balance to prove it."))
            if got["skipped"]["amounts that could not be read"]:
                say.append(f"LOOK amounts: {got['skipped']['amounts that could not be read']} line(s) in {name} have an amount this tool will not guess at. Open the file and look.")
            if len(got["rows"]) in (500, 1000, 2000, 2500, 3000, 5000, 10000):
                say.append(f"LOOK cut-off: {name} has exactly {len(got['rows']):,} lines, which often means the bank stopped there. Check that the first date is the one asked for.")
            need = got["ask_direction"] or not (f["confirmed"] or keep.get("yes"))
            if need and not (yes and (fl or not got["ask_direction"])):
                wait.append(name)
                say.append(f"ASK: show the owner these three lines from {name} and ask \"Is each one going the right way?\" Never answer for them.")
                say += ["    " + t for t in three(got["rows"])]
                if got["ask_direction"]:
                    say.append(f"    This file does not say which way money moved, so --yes is not enough. Ask for a download with separate money-in and money-out columns, or a minus on payments. If every line in it is money going out, use --flip {name}.")
                else:
                    say.append(f"    Yes: run again with --yes. Wrong way round: add --flip {name}. It is a credit card: add --card {name}.")
                continue
            saved[f["sig"]] = {"label": f["label"], "kind": f["kind"], "flip": bool(fl), "yes": bool(keep.get("yes") or yes or f["confirmed"]), "names": f["names"], "roles": f["roles"]}
            files.append({"name": name, "kind": f["kind"], "f": f, "rows": got["rows"], "balances": got["balances"], "account": len(files), "last": max(ds), "first": min(ds)})
    res = {"square": sq, "ar": ar, "ap": ap, "pnl": pl, "banks": len([f for f in files if f["kind"] == "bank"])}
    if wait:
        return res, say, wait
    say += drop_overlap(files)
    notes, single = drop_transfers(files)
    say += notes
    if single:
        net = sum(r[1] for r in single)
        say.append(f"LOOK transfers: {len(single)} transfer(s) went to or from an account you did not give me (net {dollars(net, sign=True)}). They are not counted as sales or bills. Ask which account it is and whether its balance should be in the starting cash.")
    bank = [r for f in files if f["kind"] == "bank" for r in f["rows"]]
    res["all_rows"] = bank
    if any(f["kind"] == "card" for f in files):
        buys = -sum(r[1] for f in files if f["kind"] == "card" for r in f["rows"] if r[1] < 0)
        n = max(1, max((f["last"] - f["first"]).days + 1 for f in files if f["kind"] == "card"))
        res["card_month"] = round(buys * 30.4375 / n)
        say.append(f"Card purchases run about {dollars(res['card_month'])} a month. They are counted once, when the card is paid.")
        if not bank and not sq:
            say.append("FIX history: a card file alone cannot show cash coming in or going out. Add the bank account's file, or ask the six questions.")
    if bank:
        # the weeks that every account taking in real money covers; a savings account with a little interest does not count
        came = defaultdict(int)
        for f in files:
            if f["kind"] == "bank":
                came[f["account"]] += sum(r[1] for r in f["rows"] if r[1] > 0)
        main = [k for k, v in came.items() if v >= 0.05 * sum(came.values())] or list(came)
        cover = {k: (min(f["first"] for f in files if f["account"] == k), max(f["last"] for f in files if f["account"] == k)) for k in main}
        end = min(c[1] for c in cover.values())
        start = max(max(c[0] for c in cover.values()), end - timedelta(days=399))
        if max(c[1] for c in cover.values()) != end or max(c[0] for c in cover.values()) != min(c[0] for c in cover.values()):
            say.append(f"LOOK dates: the files do not cover the same days. Only {mf.say_date(start)} to {mf.say_date(end)}, which all of them cover, is used.")
        weeks = ((end - start).days + 1) // 7
        res.update(first=start, last=end, weeks=weeks)
        if weeks < 1:
            say.append("FIX history: the export covers less than a week. Ask for at least a month, better three.")
            return res, say, wait
        frm = end - timedelta(days=7 * weeks - 1)
        res["balance"], res["no_balance"] = balance_on([f for f in files if f["kind"] == "bank"], end)
        inn = [r for r in bank if r[1] > 0 and frm <= r[0] <= end]
        odd = [r for r in inn if (NOT_SALES.search(r[2]) and not re.search(r"(?i)\bsq\b|square|stripe|clover|toast", r[2]))
               or (not PROCESSOR.search(r[2]) and r[1] > 50000 and r[1] > 0.4 * sum(x[1] for x in inn) / weeks)]
        sales = [r for r in inn if r not in odd]
        res["odd_in"] = [(d, a, mask(t, 40)) for d, a, t in odd]
        res["sales_rows"] = [(d, a) for d, a, _ in sales]
        res["sales_from"], res["sales_to"] = frm, end
        out = [r for r in bank if r[1] < 0 and frm <= r[0] <= end]
        b, rest, big, once = bills_from(out, end, set(one_time))
        res["bills"], res["everyday"], res["big"], res["once"] = b, round(sum(-r[1] for r in rest) / weeks), [(d, -a, mask(t, 40)) for d, a, t in big], once
    elif sq:
        d0, d1 = min(sq["deposits"], default=min(sq["days"])), max(sq["deposits"], default=max(sq["days"]))
        weeks = max(1, ((d1 - d0).days + 1) // 7)
        frm = d1 - timedelta(days=7 * weeks - 1)
        res.update(first=min(sq["days"]), last=max(sq["days"]), weeks=weeks, sales_rows=[(d, a) for d, a in sorted(sq["deposits"].items()) if d >= frm], sales_from=frm, sales_to=d1)
    return res, say, wait
