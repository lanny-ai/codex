#!/usr/bin/env python3
"""Margin Check: what a shop's top 10 sellers really cost, what they leave, and what a price change would have to survive.

  margin_check.py new --name "Shop name" --type cafe [--lang es]     start MarginCheck/margin.json with nothing assumed
  margin_check.py read FILE [FILE ...] [--days 30] [--yes] [--columns NAME:item=0,sold=1,sales=2,cost=3]
                                                                     read sales and cost lists: Square, Shopify, Clover, Lightspeed, QuickBooks, or the sheet below
  margin_check.py sheet                                              MarginCheck/My_Items.csv, a short sheet the owner fills in
  margin_check.py check                                              what is missing (FIX) or worth a look (LOOK)
  margin_check.py page                                               MarginCheck/Margin_Check.html
  margin_check.py whatif --item "Latte" --price 5.25                 how many sales a new price can lose before it leaves you worse off
  margin_check.py version

Run it from the folder that holds the Studio File. Money in margin.json is in dollars; the arithmetic is in whole cents.
A missing cost is unknown, never zero. Standard library only; nothing goes online. No tax, legal or lending advice.
"""
import argparse, csv, json, re, sys
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
try:
    import money_files as mf
except ImportError as e:
    sys.exit(f"Margin Check needs both of its scripts in one folder ({e}). Set up again.")
from money_files import E, cell, col, dollars, mask, money, norm, number

VERSION = "1.0"
FOLDER = Path("MarginCheck")
TOP = 10
MONTH = 30.4375
# Starting guesses, each shown as assumed until the owner gives their own number. Both pages read December 22, 2026.
CARD = {"rate_pct": 2.6, "per_sale": 0.15, "from": "Square's published in-person rate", "url": "https://squareup.com/help/us/en/article/5068-what-are-square-s-fees"}
EMPLOYER = {"pct": 11, "from": "U.S. Bureau of Labor Statistics, September 2026: legally required benefits of $2.08 on $18.36 an hour in service jobs", "url": "https://www.bls.gov/news.release/ecec.t04.htm"}
SHEET = {"en": ["Item", "Sold last month", "Price", "What you pay for it", "Bags cups and supplies each", "Minutes of work each"],
         "es": ["Artículo", "Vendidos el mes pasado", "Precio", "Lo que pagas por él", "Bolsas vasos y suministros c/u", "Minutos de trabajo c/u"]}
NO_ITEM = re.compile(r"(?i)^(custom amount|uncategorized|open item|misc(ellaneous)?|gift card.*|tip|delivery fee|shipping)$")


def cents(v):
    return None if v is None or v == "" else money(v if isinstance(v, str) else f"{v:.4f}")


def to_dollars(c):
    return None if c is None else round(c / 100, 2)


# ------------------------------------------------------------------------------------------------ reading
# confirmed: the names were seen in a real or anonymized export, or are printed in the maker's own help pages.
FORMATS = [
    ("sheet", "your own sheet", True, [["item", "sold last month", "price", "what you pay for it"], ["articulo", "vendidos el mes pasado", "precio", "lo que pagas por el"]]),
    ("square-summary", "Square item sales", True, [["item name", "items sold", "net sales"]]),
    ("square-detail", "Square items detail", True, [["item", "qty", "gross sales", "net sales", "transaction id"]]),
    ("shopify-orders", "Shopify orders", True, [["name", "lineitem quantity", "lineitem name", "lineitem price"]]),
    ("shopify-products", "Shopify products", True, [["title", ("url handle", "handle"), ("price", "variant price")]]),
    ("square-library", "Square item library", False, [["item name", "variation name", "price"]]),
    ("lightspeed-r", "Lightspeed Retail (R-Series) items", True, [["system id", ("item", "description", "item description"), "default cost"]]),
    ("lightspeed-x", "Lightspeed Retail (X-Series) products", True, [["handle", "sku", "name", "supply price", "retail price"]]),
    ("clover-items", "Clover item list", False, [["name", "price", "cost", ("price type", "clover id", "product code")]]),
    ("qbo-items", "QuickBooks product and service list", True, [["product service", ("sales price", "price")], ["product service name", ("sales price", "price")]]),
]
ITEM = ("item name", "item", "product", "product name", "name", "title", "service", "menu item", "description", "articulo", "producto")
SOLD = ("items sold", "sold last month", "qty sold", "quantity sold", "units sold", "sold", "qty", "quantity", "count", "vendidos el mes pasado")
SALES = ("net sales", "net price", "net amount", "sales", "total sales", "revenue", "gross sales", "amount")
COST = ("default unit cost", "what you pay for it", "cost per item", "unit cost", "default cost", "supply price", "purchase price", "cost", "vendor cost", "lo que pagas por el")
PRICE = ("price", "retail price", "variant price", "sales price", "default price", "unit price", "precio")


def key_of(name, var=""):
    v = norm(var)
    return norm(name) + (" " + v if v and v not in ("regular", "default title", "default", "standard") and v != norm(name) else "")


def spot(rows):
    for fid, label, ok, needs in FORMATS:
        h = mf.header(rows, needs)
        if h:
            return fid, label, ok, h[0] + 1, h[1]
    for i, r in enumerate(rows[:mf.SCAN]):
        n = [norm(c) for c in r]
        if col(n, *ITEM) is not None and (col(n, *COST) is not None or (col(n, *SOLD) is not None and (col(n, *SALES) is not None or col(n, *PRICE) is not None))):
            return "other", "an item list", False, i + 1, n
    return None


def read_items(fid, rows, start, n, cols=None):
    """(sales {key: record}, costs {key: record}, notes). Amounts in cents. Sales are after discounts and refunds, before tax and tips."""
    sales, costs, skipped = OrderedDict(), OrderedDict(), Counter()
    c = cols or {"item": col(n, *ITEM), "var": col(n, "item variation", "variation name", "price point name", "option1 value", "variant option one value"), "sku": col(n, "sku", "variant sku", "custom sku", "lineitem sku", "item sku"),
                 "sold": col(n, *SOLD), "sales": col(n, *SALES), "cost": col(n, *COST), "price": col(n, *PRICE), "gross": col(n, "gross sales"),
                 "supplies": col(n, "bags cups and supplies each", "bolsas vasos y suministros c u"), "minutes": col(n, "minutes of work each", "minutos de trabajo c u")}
    g = lambda r, k: cell(r, c.get(k))
    if fid == "square-detail":
        c.update(item=n.index("item"), sold=n.index("qty"), var=col(n, "price point name"))
    if fid == "qbo-items":
        c["item"], c["cost"] = col(n, "product service", "product service name"), col(n, "purchase price", "cost")
    if fid == "lightspeed-r":
        c["item"] = col(n, "item", "description", "item description")
    if fid == "shopify-orders":
        return shopify_orders(rows, start, n)
    title = ""
    for r in rows[start:]:
        if not any(str(x).strip() for x in r):
            continue
        name = g(r, "item")
        if fid == "shopify-products":       # the title is only on a product's first line
            title = name or title
            name = title
        if not name:
            skipped["lines with no item name"] += 1
            continue
        if mf.TOTAL_ROW.search(name) and money(g(r, "price")) is None:
            skipped["totals"] += 1
            continue
        var, sku = g(r, "var"), g(r, "sku")
        k = key_of(name, var)
        shown = name + (f" ({var})" if k != norm(name) else "")
        cost = money(g(r, "cost"))
        price = money(g(r, "price"))
        if c.get("cost") is not None or price is not None:
            if k in costs and costs[k]["cost"] not in (None, 0) and cost not in (None, 0) and costs[k]["cost"] != cost:
                costs[k]["mixed"] = True
            if k not in costs or costs[k]["cost"] in (None, 0):
                costs[k] = {"name": shown, "sku": sku, "cost": cost, "price": price, "supplies": money(g(r, "supplies")), "minutes": number(g(r, "minutes"))}
        q = number(g(r, "sold"))
        if q is None:
            continue
        rung = q
        if fid == "square-summary":
            back = number(cell(r, col(n, "items refunded"))) or 0
            q -= abs(back)
        s = money(g(r, "sales"))
        if s is None and fid in ("sheet", "other") and price is not None:
            s = round(price * q)
        if s is None:
            skipped["lines with no sales amount"] += 1
            continue
        x = sales.setdefault(k, {"name": shown, "sku": sku, "sold": 0.0, "rung": 0.0, "net": 0, "gross": 0})
        x["sold"] += q
        x["rung"] += rung
        x["net"] += s
        x["gross"] += money(g(r, "gross")) or 0
        x["gross_seen"] = c.get("gross") is not None
    return sales, costs, skipped


def shopify_orders(rows, start, n):
    c = {k: col(n, v) for k, v in {"id": "name", "status": "financial status", "sub": "subtotal", "total": "total", "back": "refunded amount", "qty": "lineitem quantity", "item": "lineitem name",
                                   "price": "lineitem price", "sku": "lineitem sku", "off": "lineitem discount"}.items()}
    orders, skipped, sales = OrderedDict(), Counter(), OrderedDict()
    for r in rows[start:]:
        if cell(r, c["id"]) and cell(r, c["item"]):
            orders.setdefault(cell(r, c["id"]), []).append(r)
    for rs in orders.values():
        head = rs[0]
        if re.search(r"(?i)void", cell(head, c["status"])):
            skipped["voided orders"] += 1
            continue
        lines = [(r, number(cell(r, c["qty"])) or 0, money(cell(r, c["price"])) or 0) for r in rs]
        gross = sum(round(q * p) for _, q, p in lines)
        sub, total, back = money(cell(head, c["sub"])), money(cell(head, c["total"])), money(cell(head, c["back"])) or 0
        share = (sub / gross if sub is not None and gross else 1) * (1 - min(1, back / total) if total else 1)      # order discounts and refunds spread over the lines
        for r, q, p in lines:
            k = norm(cell(r, c["item"]).replace(" - ", " "))
            x = sales.setdefault(k, {"name": cell(r, c["item"]), "sku": cell(r, c["sku"]), "sold": 0.0, "rung": 0.0, "net": 0, "gross": 0, "gross_seen": True})
            x["rung"] += q
            x["sold"] += q * (1 - min(1, back / total) if total else 1)
            x["gross"] += round(q * p)
            x["net"] += round(q * p * share)
    return sales, OrderedDict(), skipped


def match(sale_key, sale, costs, by_sku):
    """The cost line for a sold item: by SKU, then by name with its variation, then by name when only one cost carries it."""
    if sale["sku"] and len(by_sku.get(sale["sku"], ())) == 1:
        return by_sku[sale["sku"]][0], "SKU"
    if sale_key in costs:
        return costs[sale_key], "name"
    near = [v for k, v in costs.items() if k.startswith(sale_key + " ")]
    if near and len({v["cost"] for v in near}) == 1:
        return near[0], "name"
    base = norm(re.sub(r"\([^)]*\)$", "", sale["name"]))
    return (costs[base], "name") if base in costs else (None, "several costs" if near else "")


def cmd_read(a):
    plan = load_plan()
    saved_p = FOLDER / "columns.json"
    saved = mf.load_json(saved_p, "") if saved_p.is_file() else {}
    columns = {}
    for x in a.columns or ():
        nm, _, spec = x.rpartition(":")
        try:
            columns[Path(nm).name] = {k.strip(): int(v) for k, v in (y.split("=") for y in spec.split(","))}
        except ValueError:
            sys.exit("--columns is NAME:item=0,sold=1,sales=2,cost=3,price=4 (columns are counted from 0)")
    sales, costs, bad, wait, sheet = OrderedDict(), OrderedDict(), 0, [], False
    for p in a.files:
        name = Path(p).name
        try:
            tabs = mf.tables(p)
        except mf.Unreadable as e:
            print(f"FIX file: {name} was not read: {e}.")
            bad += 1
            continue
        got = False
        for tab, rows in tabs:
            if columns.get(name):
                cc = columns[name]
                s0 = next((i for i, r in enumerate(rows) if cell(r, cc.get("item")) and any(number(cell(r, cc[k])) is not None for k in cc if k != "item")), 0)
                f = ("other", "an item list", False, s0, [])
            else:
                cc, f = None, spot(rows)
            if not f:
                continue
            got = True
            fid, label, ok, start, n = f
            s, co, skipped = read_items(fid, rows, start, n, cc)
            sig = "|".join(n) or name
            print(f"{name}{' (' + tab + ')' if len(tabs) > 1 else ''}: {label}. " + ", ".join(x for x in (f"{len(s)} items sold, {dollars(sum(v['net'] for v in s.values()))} net sales" if s else "",
                  f"{sum(1 for v in co.values() if v['cost'])} of {len(co)} items have a cost" if co and not (s and not any(v['cost'] for v in co.values())) else "") if x) + "."
                  + (" Left out: " + ", ".join(f"{c} {k}" for k, c in skipped.items()) + "." if skipped else ""))
            if not (ok or saved.get(sig) or a.yes):
                wait.append(name)
                print(f"ASK: show the owner these lines from {name} and ask \"Is this what you pay for each one, or what you charge?\" Never answer for them.")
                for v in [v for v in co.values() if v["cost"]][:3] or list(co.values())[:3]:
                    print(f"    {mask(v['name'], 40)}: you charge {dollars(v['price'], True)}, you pay {dollars(v['cost'], True)}")
                for v in list(s.values())[:3] if not co else []:
                    print(f"    {mask(v['name'], 40)}: sold {v['sold']:g}, {dollars(v['net'], True)}")
                continue
            if not ok:
                saved[sig] = {"label": label, "yes": True}
            sheet = sheet or fid == "sheet"
            if any(k in sales for k in s):
                print(f"LOOK twice: {name} has items that are in another sales file too. They were added together. If the files cover the same days, read only one of them.")
            for k, v in s.items():
                if k in sales:
                    for z in ("sold", "rung", "net", "gross"):
                        sales[k][z] += v[z]
                else:
                    sales[k] = v
            for k, v in co.items():
                if k not in costs or not costs[k]["cost"]:
                    costs[k] = v
        if not got:
            bad += 1
            print(f"FIX file: {name} has no columns this tool knows. Its first line reads: {', '.join(mask(c, 24) for c in tabs[0][1][0][:10])}. Ask which column is the item, how many sold, the sales and the cost, then use --columns.")
    if saved:
        mf.save_json(saved_p, saved)
    if wait:
        print(f"NEXT: show the owner the lines above, then run read again with --yes. Nothing was saved from {', '.join(wait)}.")
        sys.exit(3)
    by_sku = defaultdict(list)
    for v in costs.values():
        if v["sku"]:
            by_sku[v["sku"]].append(v)
    if sales:
        loose = [v for k, v in sales.items() if NO_ITEM.search(v["name"])]
        real = {k: v for k, v in sales.items() if not NO_ITEM.search(v["name"]) and v["sold"] > 0 and v["net"] > 0}
        old = {norm(i["name"]): i for i in plan["items"]}
        plan["items"] = []
        for k, v in sorted(real.items(), key=lambda x: -x[1]["net"])[:TOP]:
            m, how = match(k, v, costs, by_sku)
            it = old.get(norm(v["name"]), blank_item(v["name"]))
            it.update(sold=round(v["sold"], 2), net_sales=to_dollars(v["net"]))
            if m and m["price"]:
                it["price"] = to_dollars(m["price"])
            elif v.get("gross_seen") and v["gross"] > 0 and v["rung"] > 0:
                it["price"] = to_dollars(round(v["gross"] / v["rung"]))
            if m:
                fill_cost(it, m)
            elif how == "several costs":
                print(f"LOOK cost: {v['name']} has more than one cost in the list (sizes or versions). Ask which one, or use the usual size.")
            plan["items"].append(it)
        plan["total_sales"] = to_dollars(sum(v["net"] for v in sales.values()))
        if a.days:
            plan["days"] = a.days
        elif plan.get("days") is None and sheet:
            plan["days"] = 30       # the sheet asks for last month
        if loose:
            print(f"LOOK no-name: {dollars(sum(v['net'] for v in loose))} was rung up with no item name ({', '.join(v['name'] for v in loose[:3])}). Those sales cannot be costed.")
    elif costs:
        n = 0
        for it in plan["items"]:
            m, _ = match(norm(it["name"]), {"sku": "", "name": it["name"]}, costs, by_sku)
            if m and m["cost"]:
                fill_cost(it, m)
                n += 1
        print(f"Costs filled in for {n} of {len(plan['items'])} items." if plan["items"] else "This file has costs but not how many sold. Ask for the item sales report too, or which 10 sell most and about how many a month.")
    mf.save_json(plan_path(), plan)
    none = [i["name"] for i in plan["items"] if i["goods_cost"] is None and i["kind"] == "product"]
    if plan["items"]:
        net = lambda i: cents(i["net_sales"]) if i["net_sales"] is not None else round((cents(i["price"]) or 0) * (i["sold"] or 0))
        top = sum(net(i) for i in plan["items"])
        print(f"\nTop {len(plan['items'])} by sales, {dollars(top)}" + (f" of {dollars(cents(plan['total_sales']))}" if plan.get("total_sales") else "") + ":")
        for i in plan["items"]:
            print(f"- {i['name']}: sold {i['sold'] or 0:g}, {dollars(net(i))}, " + (f"cost {dollars(cents(i['goods_cost']), True)}" if i["goods_cost"] is not None else "cost not known"))
    if none:
        print(f"ASK: {len(none)} of these have no cost: {', '.join(none)}. Ask for the latest supplier invoice, or what they pay for each. Blank or zero stays unknown.")
    if plan["items"] and not plan.get("days"):
        print("ASK: how many days does this sales report cover? Write it in days.")
    print("NEXT: fill in margin.json from the owner's answers, then margin_check.py check")
    sys.exit(1 if bad and not plan["items"] else 0)


def fill_cost(it, m):
    if m["cost"]:       # a zero in an item list means nobody filled it in
        it.update(goods_cost=to_dollars(m["cost"]), goods_source="yours")
        if m.get("mixed"):
            print(f"LOOK cost: {it['name']} appears with two different costs. The first one is used; ask which is right.")
    if m.get("supplies") is not None:
        it.update(supplies=to_dollars(m["supplies"]), supplies_source="yours")
    if m.get("minutes") is not None:
        it.update(minutes=m["minutes"], minutes_source="yours")
    if m.get("price") and not it.get("price"):
        it["price"] = to_dollars(m["price"])


# ------------------------------------------------------------------------------------------------ the arithmetic
def blank_item(name):
    return {"name": name, "kind": "product", "sold": None, "price": None, "net_sales": None, "goods_cost": None, "goods_source": "", "waste_pct": None, "waste_source": "",
            "supplies": None, "supplies_source": "", "minutes": None, "minutes_source": "", "who": "staff"}


def blank(name="", typ="", lang="en"):
    return {"margin_version": 1, "lang": lang, "business": {"name": name, "type": typ, "state": ""}, "days": None, "total_sales": None, "items": [],
            "card": {"all_in_pct": None, "rate_pct": None, "per_sale": None, "average_sale": None, "share_on_cards_pct": None, "source": ""},
            "labor": {"wage": None, "source": "", "employer_extra_pct": None, "employer_source": "", "billable_pct": None, "billable_source": ""},
            "owner": {"hours_per_week": None, "wage": None, "source": ""}, "overhead_month": None, "overhead_source": "", "time_is_the_limit": None, "what_if": []}


def card_fee(plan, price):
    """(cents, "yours" or "assumed") for one item: the percent, plus its share of the per-sale charge."""
    c = plan["card"]
    if c.get("all_in_pct") is not None:
        return round(price * c["all_in_pct"] / 100), c.get("source") or "yours"
    rate, per = c.get("rate_pct"), cents(c.get("per_sale"))
    src = c.get("source") or "yours"
    if rate is None:
        rate, per, src = CARD["rate_pct"], cents(CARD["per_sale"]), "assumed"
    share = 1 if c.get("share_on_cards_pct") is None else c["share_on_cards_pct"] / 100
    if c.get("share_on_cards_pct") is None:
        src = "assumed"
    avg = cents(c.get("average_sale")) or max(price, 1)
    return round((price * rate / 100 + (per or 0) * min(1, price / avg)) * share), src


def price_words(c):
    """A posted price as an owner writes it: $123, $5.25."""
    return dollars(c, c % 100 != 0)


def table_money(c):
    """In a table: cents under $1,000, whole dollars above, so the columns fit a phone."""
    return dollars(c, abs(c) < 100_000)


def pct(x):
    """A half goes up: 22.5% is shown as 23%."""
    return f"{int(x * 100 + (.5 if x >= 0 else -.5) + (1e-9 if x >= 0 else -1e-9))}%"


def fee_on_more(plan):
    """The part of one more dollar of price that goes to card fees. The per-sale charge does not grow with the price."""
    c = plan["card"]
    if c.get("all_in_pct") is not None:
        return c["all_in_pct"] / 100
    rate = CARD["rate_pct"] if c.get("rate_pct") is None else c["rate_pct"]
    return rate / 100 * (1 if c.get("share_on_cards_pct") is None else c["share_on_cards_pct"] / 100)


def hour_cost(plan, who):
    """What an hour of work costs with employer costs on top, and whether that is the owner's own figure."""
    l, o = plan["labor"], plan["owner"]
    w, src = (cents(o.get("wage")), o.get("source")) if who == "owner" else (cents(l.get("wage")), l.get("source"))
    if w is None:
        return None, ""
    x = l.get("employer_extra_pct")
    return round(w * (1 + (EMPLOYER["pct"] if x is None else x) / 100)), "assumed" if x is None or src == "assumed" or l.get("employer_source") == "assumed" else "yours"


def cost_up(plan):
    """Every item with each part of its cost, in cents, and where each figure comes from."""
    out = []
    for it in plan["items"]:
        net, sold = cents(it["net_sales"]), float(it["sold"])
        if net is None:
            net = round(cents(it["price"]) * sold)
        got = round(net / sold)
        r = {"name": it["name"], "kind": it["kind"], "sold": sold, "net": net, "got": got, "posted": cents(it.get("price")) or got, "src": {}, "minutes": it.get("minutes"), "who": it.get("who", "staff")}
        r["discount"] = max(0, r["posted"] - got)
        base, w = cents(it.get("goods_cost")), it.get("waste_pct")
        r["known"] = base is not None and (base > 0 or it["kind"] == "service")
        r["goods"], r["src"]["goods"] = (base if r["known"] else None), it.get("goods_source") or "yours"
        r["waste"] = round(base / (1 - w / 100)) - base if r["known"] and w else 0
        r["src"]["waste"] = it.get("waste_source") or ("assumed" if w is None else "yours")
        s = cents(it.get("supplies"))
        r["supplies"], r["src"]["supplies"] = s or 0, it.get("supplies_source") or ("assumed" if s is None else "yours")
        r["card"], r["src"]["card"] = card_fee(plan, got)
        r["labor"], r["src"]["labor"], r["hours"] = 0, "", None
        if it.get("minutes"):
            rate, src = hour_cost(plan, r["who"])
            b = plan["labor"].get("billable_pct") if it["kind"] == "service" else None
            r["hours"] = it["minutes"] / 60
            if rate is not None:
                r["labor"] = round(rate * it["minutes"] / 60 / ((b or 100) / 100))
            r["src"]["labor"] = "assumed" if src == "assumed" or it.get("minutes_source") == "assumed" or (it["kind"] == "service" and plan["labor"].get("billable_source") == "assumed") else "yours"
        if r["known"]:
            r["cost"] = r["goods"] + r["waste"] + r["supplies"] + r["card"] + r["labor"]
            r["keep"] = got - r["cost"]
            r["before_work"] = r["keep"] + r["labor"]       # left after goods and fees, before anyone is paid for the time
            r["total"] = net - round((r["cost"]) * sold)
            r["margin"], r["markup"] = r["keep"] / got if got else 0, r["keep"] / r["cost"] if r["cost"] else None
            r["per_hour"] = round(r["before_work"] / r["hours"]) if r["hours"] else None
        out.append(r)
    return out


def ranked(plan, rows):
    known = [r for r in rows if r["known"]]
    if plan.get("time_is_the_limit") and any(r["per_hour"] is not None for r in known):      # goods that take no work time come after, by dollars
        return sorted(known, key=lambda r: (r["per_hour"] is None, -(r["per_hour"] or 0), -r["total"], r["name"])), True
    return sorted(known, key=lambda r: (-r["total"], r["name"])), False


def break_even(plan, r, new):
    """What a new posted price does to one item. The wages are left out on purpose: staff are usually paid whether or not one
    more is sold, so this gives the smaller, safer number of sales that can be lost."""
    d = (new - r["posted"]) * (r["got"] / r["posted"] if r["posted"] else 1)       # usual discounts keep their share
    now = r["before_work"]
    extra = d * (1 - fee_on_more(plan))
    then = now + extra
    out = {"item": r["name"], "from": r["posted"], "to": new, "extra": round(extra), "now": now, "then": round(then)}
    if then <= 0 or now <= 0:
        out["lose"] = out["need"] = None
    else:
        out["lose"] = (1 - now / then) if extra > 0 else 0
        out["need"] = (now / then - 1) if extra < 0 else 0
    return out


def step_up(p, at_least):
    """A price an owner would really post, at or above at_least."""
    s = 25 if p < 2000 else 100 if p < 10000 else 500
    return -(-round(at_least) // s) * s


def shop(plan, rows):
    """The month as a whole, in cents: what the costed items leave before and after the owner is paid."""
    f = MONTH / plan["days"]
    known = [r for r in rows if r["known"]]
    own = lambda r: r["labor"] if r["who"] == "owner" else 0
    items = round(sum(r["total"] + round(own(r) * r["sold"]) for r in known) * f)       # the owner's own time is taken once, below
    sales = round(sum(r["net"] for r in known) * f)
    total = cents(plan.get("total_sales"))
    rest_sales = max(0, round(total * f) - sales) if total else 0
    rest = round(rest_sales * items / sales) if sales and rest_sales > 0.02 * sales else 0
    over = cents(plan.get("overhead_month"))
    rate, src = hour_cost(plan, "owner")
    hrs = plan["owner"].get("hours_per_week")
    pay = round(rate * hrs * MONTH / 7) if rate is not None and hrs is not None else None
    before = items + rest - over if over is not None else None
    return {"items": items, "sales": sales, "rest": rest, "rest_sales": rest_sales if rest else 0, "overhead": over, "before": before, "pay": pay, "pay_src": src, "after": before - pay if before is not None and pay is not None else None}


def no_time(items):
    """Products nobody gave a work time for, when others have one. Left out in silence, they would look better than they are."""
    get = lambda i: i.get("minutes")
    return [i for i in items if i.get("kind") == "product" and get(i) is None] if any(i.get("kind") == "product" and get(i) is not None for i in items) else []


def problems(plan):
    fix, look = [], []
    if not plan["items"]:
        fix.append("items: there are no items yet. Read a sales report, or ask for the top sellers one at a time")
    if len(plan["items"]) > TOP:
        look.append(f"items: {len(plan['items'])} items. Start with the top {TOP}; the page gets hard to read past that")
    if not plan.get("days"):
        fix.append("days: how many days do these sales cover? Write it in days")
    for i in plan["items"]:
        t = i.get("name") or "an item with no name"
        if i.get("kind") not in ("product", "service"):
            fix.append(f"kind: {t} is a product or a service")
        if not i.get("sold") or i["sold"] <= 0:
            fix.append(f"sold: {t} needs how many were sold")
        if cents(i.get("net_sales")) is None and cents(i.get("price")) is None:
            fix.append(f"price: {t} needs its price or its net sales")
        elif cents(i.get("net_sales")) is not None and cents(i["net_sales"]) <= 0:
            fix.append(f"price: {t} has no sales after refunds. Leave it out")
        if i.get("kind") == "product" and not cents(i.get("goods_cost")):
            look.append(f"cost: {t} has no cost, so it is shown as not known. Ask what they pay for it")
        if i.get("kind") == "service" and i.get("goods_cost") is None:
            fix.append(f"cost: {t}: ask what materials or product each one uses (0 is fine for a service)")
        if i.get("kind") == "service" and not i.get("minutes"):
            fix.append(f"minutes: {t} is a service. Ask how many minutes of work it takes, start to finish")
        if i.get("minutes") and i.get("who") not in ("staff", "owner"):
            fix.append(f"who: {t}: who does the work, staff or owner")
        if i.get("minutes") and i.get("who") == "staff" and plan["labor"].get("wage") is None:
            fix.append("wage: ask what the people who do this work are paid an hour") if not any(x.startswith("wage") for x in fix) else None
        if i.get("waste_pct") is not None and not 0 <= i["waste_pct"] < 90:
            fix.append(f"waste: {t}: waste_pct is a percent from 0 to 90")
        if i.get("price") and i.get("goods_cost") and cents(i["goods_cost"]) > cents(i["price"]):
            look.append(f"cost: {t} costs more than its price. Ask whether that is the cost of one, or of a case")
    if any(i.get("kind") == "service" for i in plan["items"]):
        b = plan["labor"].get("billable_pct")
        if b is None:
            fix.append("billable: of the hours you pay for, how many are billed to customers? 30 of 40 is 75. Write it in labor.billable_pct")
        elif not 0 < b <= 100:
            fix.append("billable: labor.billable_pct is a percent from 1 to 100")
    o = plan["owner"]
    if o.get("wage") is None or o.get("hours_per_week") is None:
        fix.append("owner-pay: ask how many hours a week the owner works in the shop, and what they would have to pay someone else an hour to do it")
    if plan.get("overhead_month") is None:
        look.append("overhead: ask for the monthly fixed bills (rent, utilities, insurance, software, wages not tied to one item). Without them the page stops at what the items leave")
    if all(i.get("waste_pct") is None for i in plan["items"]) and any(i.get("kind") == "product" for i in plan["items"]):
        look.append("waste: nobody has said how much is thrown out, broken or given away. It counts as 0 and is marked assumed. Ask once")
    if all(i.get("supplies") is None for i in plan["items"]):
        look.append("supplies: bags, cups, wrap and labels count as 0 and are marked assumed. Ask once")
    if plan["card"].get("all_in_pct") is None and plan["card"].get("rate_pct") is None:
        look.append(f"card: using {CARD['rate_pct']}% + {round(CARD['per_sale'] * 100)} cents ({CARD['from']}), marked assumed. Best is the owner's own: last month's card fees divided by last month's sales")
    if plan["labor"].get("employer_extra_pct") is None and (o.get("wage") is not None or plan["labor"].get("wage") is not None):
        look.append(f"employer-costs: adding {EMPLOYER['pct']}% on top of wages for payroll taxes and required insurance, marked assumed. Best is the owner's payroll report")
    if no_time(plan["items"]):
        look.append(f"work: {', '.join(i['name'] for i in no_time(plan['items']))}: no work time yet, so they look better than they are and the page says so. Ask, and write 0 minutes where there is none")
    if plan.get("time_is_the_limit") is None and any(i.get("minutes") for i in plan["items"]):
        look.append("limit: ask \"Are you turning work away because there are not enough hours?\" If yes, set time_is_the_limit to true and the list ranks by what each hour brings in")
    return fix, look


# ------------------------------------------------------------------------------------------------ the page
def moves(plan, rows, es):
    """No more than three, the largest dollars first. Never "drop it", never a sales forecast."""
    f = MONTH / plan["days"]
    known, unknown = [r for r in rows if r["known"]], [r for r in rows if not r["known"]]
    out, wi = [], []
    all_net = sum(r["net"] for r in rows) or 1
    miss = sum(r["net"] for r in unknown)
    if unknown:
        names = ", ".join(r["name"] for r in unknown[:3]) + (("…" if len(unknown) > 3 else ""))
        out.append((miss if miss >= 0.25 * all_net else 2, f"Averigua el costo de {names}." if es else f"Find the cost of {names}.",
                    f"Son {miss / all_net:.0%} de las ventas de esta lista y todavía no se sabe si dejan dinero. Mira la última factura del proveedor." if es
                    else f"That is {miss / all_net:.0%} of the sales on this list, and nobody knows yet if it makes money. Look at the latest supplier invoice."))
    for r in sorted((r for r in known if r["keep"] < 0), key=lambda r: r["total"])[:2]:
        m = fee_on_more(plan)
        need = step_up(r["posted"], r["posted"] * (r["cost"] - m * r["got"]) / (1 - m) / r["got"])
        b = break_even(plan, r, need)
        wi.append(b)
        lost = -round(r["total"] * f)
        tail = ("" if r["before_work"] <= 0 else (" Todavía ayuda a cubrir gastos fijos cuando el personal ya está ahí, así que cambia el precio, el tiempo o el costo antes de pensar en quitarlo." if es
                else " It still helps cover fixed bills when staff are there anyway, so change the price, the time or the cost before you think about stopping it."))
        out.append((lost, f"{r['name']}: sube el precio de {price_words(r['posted'])} a {price_words(need)}, o baja su costo." if es else f"{r['name']}: raise the posted price from {price_words(r['posted'])} to {price_words(need)}, or bring its cost down.",
                    (f"Hoy cada venta cuesta {dollars(r['cost'], True)} y entran {dollars(r['got'], True)}. Eso son {dollars(lost)} al mes." if es else f"Each one costs you {dollars(r['cost'], True)} and brings in {dollars(r['got'], True)}. That is {dollars(lost)} a month.") + tail))
    good = [r for r in known if r["keep"] >= 0]
    if plan.get("time_is_the_limit"):
        h = sorted((r for r in known if r["per_hour"] is not None), key=lambda r: -r["per_hour"])
        if len(h) > 1 and h[0]["per_hour"] > 1.15 * h[-1]["per_hour"]:
            out.append((round((h[0]["per_hour"] - h[-1]["per_hour"]) * 4.35), f"Llena primero tus horas con {h[0]['name']}." if es else f"Fill your open hours with {h[0]['name']} first.",
                        f"Deja {dollars(h[0]['per_hour'])} por hora de trabajo, antes de pagar a quien lo hace. {h[-1]['name']} deja {dollars(h[-1]['per_hour'])}." if es
                        else f"It leaves {dollars(h[0]['per_hour'])} for each hour of work, before paying whoever does it. {h[-1]['name']} leaves {dollars(h[-1]['per_hour'])}."))
    if good:
        # Only the thinnest third, so "among the lowest on your list" is always true. Of those, the biggest sellers first.
        thinnest = sorted(good, key=lambda r: r["margin"])[:max(1, -(-len(good) // 3))]
        for thin in sorted(thinnest, key=lambda r: -r["net"])[:2]:
            new = step_up(thin["posted"], thin["posted"] * 1.04)
            b = break_even(plan, thin, new if new > thin["posted"] else thin["posted"] + 25)
            wi.append(b)
            n, new = lose_words(b, es), b["to"]
            out.append((max(1, round(b["extra"] * thin["sold"] * f)), f"Mira un precio de {price_words(new)} para {thin['name']} (hoy {price_words(thin['posted'])})." if es else f"Look at {price_words(new)} for {thin['name']} (now {price_words(thin['posted'])}).",
                        f"De cada venta te queda el {pct(thin['margin'])} del precio, de lo más bajo de tu lista. {n}" if es else f"You keep {pct(thin['margin'])} of the price, among the lowest on your list. {n}"))
    out.sort(key=lambda x: -x[0])
    for w in plan.get("what_if") or []:
        r = next((r for r in known if norm(r["name"]) == norm(w.get("item"))), None)
        if r and cents(w.get("price")):
            wi.insert(0, break_even(plan, r, cents(w["price"])))
    seen, uniq = set(), []
    for b in wi:
        if (b["item"], b["to"]) not in seen:
            seen.add((b["item"], b["to"]))
            uniq.append(b)
    return [(a, b) for _, a, b in out[:3]], uniq[:4]


def lose_words(b, es):
    if b["lose"] is None:
        return "No alcanza a cubrir lo que cuesta." if es else "It does not cover what it costs."
    if b["to"] >= b["from"]:
        n = int(b["lose"] * 100 + 1e-9)
        return (f"Podrías vender hasta {n} menos de cada 100 y quedar igual. No es un pronóstico de ventas." if es else f"You could sell up to {n} fewer out of every 100 and be no worse off. That is not a sales forecast.")
    n = -int(-b["need"] * 100 // 1)
    return f"Tendrías que vender {n} más por cada 100 para quedar igual." if es else f"You would have to sell {n} more for every 100 to be no worse off."


PARTS = (("goods", "Goods", "Mercancía", "#7c8cff"), ("waste", "Waste", "Merma", "#b06bff"), ("supplies", "Supplies", "Suministros", "#4f6bd8"), ("labor", "Work", "Trabajo", "#ff9d5c"), ("card", "Card fee", "Tarjeta", "#8f9bbb"), ("discount", "Discount", "Descuento", "#56618a"))
KEEP = "#4df0b4"


def tint(m):
    """The deeper blue keeps less of each sale, the bright one keeps more. White text reads on all of them."""
    k = max(0.0, min(1.0, m / 0.75))
    a, b = (38, 44, 98), (4, 112, 140)
    c = [round(x + (y - x) * k) for x, y in zip(a, b)]
    return f"linear-gradient(155deg,rgb({min(255, c[0] + 14)},{min(255, c[1] + 14)},{min(255, c[2] + 26)}),rgb({c[0]},{c[1]},{c[2]}))"


def squares(vals, w, h):
    """Split a w by h box into one tile per value, each tile's area its share, as close to square as it goes."""
    tot, out, x, y, W, H = sum(vals), [], 0.0, 0.0, w, h
    vals = [v * w * h / tot for v in vals]
    while vals:
        side, n, best = min(W, H), 1, None
        while n <= len(vals):
            s = sum(vals[:n])
            worst = max(max(side * side * v / (s * s), s * s / (side * side * v)) for v in vals[:n])
            if best is not None and worst > best:
                break
            best, n = worst, n + 1
        row, vals = vals[:n - 1], vals[n - 1:]
        t = sum(row) / side
        pos = 0.0
        for v in row:
            out.append((x, y + pos, t, v / t) if W >= H else (x + pos, y, v / t, t))
            pos += v / t
        if W >= H:
            x, W = x + t, W - t
        else:
            y, H = y + t, H - t
    return out


def money_map(order, f, es):
    """The picture: every item as a tile. Bigger leaves more dollars a month, brighter keeps more of each sale, red loses."""
    rows = sorted((r for r in order if round(r["total"] * f)), key=lambda r: -abs(r["total"]))
    if not rows:
        return ""
    o = []
    for cls, w, h in (("w", 1120, 440), ("n", 360, 480)):
        o.append(f'<div class="map {cls}">')
        for n, (r, (x, y, a, b)) in enumerate(zip(rows, squares([max(abs(r["total"]), .012 * sum(abs(q["total"]) for q in rows)) for r in rows], w, h))):
            m, lost = dollars(round(r["total"] * f)), r["total"] < 0
            small = a < 128 or b < (86 if cls == "w" else 92)
            tiny = a < (74 if cls == "w" else 56) or b < 46
            size = " big" if n == 0 and a * b > .16 * w * h and a > .3 * h else " s" if a < 96 or b < 62 else ""
            keeps = (f"pierdes {pct(-r['margin'])}" if es else f"you lose {pct(-r['margin'])}") if lost else (f"te queda {pct(r['margin'])}" if es else f"you keep {pct(r['margin'])}")
            bg = "linear-gradient(155deg,#e0463f,#8e1d3a)" if lost else tint(r["margin"])
            last = f'<div><b>{m}</b>' + ("" if small else f'<i>{keeps}</i>') + "</div>"
            o.append(f'<div class="t{size}" style="left:{100 * x / w:.2f}%;top:{100 * y / h:.2f}%;width:{100 * a / w:.2f}%;height:{100 * b / h:.2f}%" title="{E(r["name"])}: {m}"><div style="background:{bg}">'
                     + (f'<span class="one">{E(r["name"])} {m}</span>' if tiny and a > 110 and b > 22 else "" if tiny else f'<span>{E(r["name"])}</span>{last}') + "</div></div>")
        o.append("</div>")
    return "".join(o)


def steps(s, es):
    """From what the items leave to what is left once the owner is paid, one bar at a time."""
    have = s["items"] + s["rest"]
    if s["before"] is None:
        return ""
    seq = [("Lo que dejan tus ventas" if es else "Your sales leave", 0, have, "#5ce1ff"), ("Gastos fijos" if es else "Fixed bills", have, s["before"], "#7c8cff")]
    if s["pay"] is not None:
        seq.append(("Tu sueldo de reemplazo" if es else "Your own pay", s["before"], s["after"], "#ffc46b"))
        end = s["after"]
    else:
        end = s["before"]
    seq.append((("Lo que falta" if end < 0 else "Lo que queda") if es else ("What is missing" if end < 0 else "What is left"), 0, end, "#ff6b61" if end < 0 else KEEP))
    lo, hi = min(0, *(min(a, b) for _, a, b, _ in seq)), max(a if a > b else b for _, a, b, _ in seq)
    X = lambda v: 100 * (v - lo) / ((hi - lo) or 1)
    o = [f'<section class="flow"><h2>{"De tus ventas a tu bolsillo, en un mes" if es else "From your sales to your pocket, in a month"}</h2><div class="tl">']
    for n, (name, a, b, c) in enumerate(seq):
        l, r = X(min(a, b)), X(max(a, b))
        v = b if n in (0, len(seq) - 1) else b - a
        inside = r - l > 30
        place = f"left:calc({l:.2f}% + 14px);color:#070a14" if inside else f"left:calc({r:.2f}% + 12px)" if r < 72 else f"right:calc({100 - l:.2f}% + 12px)"
        o.append(f'<div class="r"><span>{E(name)}</span><div class="bar"><i style="left:{l:.2f}%;width:{max(.6, r - l):.2f}%;background:linear-gradient(90deg,{c},color-mix(in srgb,{c} 72%,#fff));box-shadow:0 0 34px -8px {c}"></i><b style="{place}">{dollars(v)}</b></div></div>')
    return "".join(o) + "</div></section>"


def mix_row(r, cols):
    """One item's posted price, cut into where it goes."""
    parts = [(r[k] or 0, c) for k, _, _, c in PARTS] + [(max(0, r["keep"]), KEEP)]
    tot = sum(v for v, _ in parts) or 1
    return f'<tr class="mix"><td colspan="{cols}"><div class="mixbar">' + "".join(f'<i style="width:{100 * v / tot:.2f}%;background:{c}"></i>' for v, c in parts if v > 0) + "</div></td></tr>"


LIVE = """
const D=%s,$=q=>document.querySelector(q),s=$('#item'),r=$('#price'),W=D.words;
const m=(c,d)=>(c<0?'-':'')+'$'+(Math.abs(c)/100).toLocaleString('en-US',d?{minimumFractionDigits:2,maximumFractionDigits:2}:{maximumFractionDigits:0});
function pick(){const i=D.items[+s.value];r.min=Math.max(i.step,Math.round(i.p*.8/i.step)*i.step);r.max=Math.round(i.p*1.4/i.step)*i.step;r.step=i.step;r.value=Math.min(+r.max,i.go);$('#pn').textContent=m(i.p,1);go()}
function go(){const i=D.items[+s.value],p=+r.value,x=Math.abs(p-i.p)<i.step/2?0:(p-i.p)*i.k,k=i.keep+x,then=i.now+x,q=x?p:i.p;
$('#po').textContent=m(q,1);$('#rk').textContent=m(k,1);$('#rk').className=k<0?'neg':'';
$('#rm').textContent=m(i.tot+x*i.n);$('#rm').className=k<0?'neg':'';
const L=$('#rl'),T=$('#rt');if(!x){L.textContent=W[0];T.textContent=''}else if(then<=0||i.now<=0){L.textContent=W[1];T.textContent=''}else if(x>0){L.textContent=Math.floor(100*(1-i.now/then)+1e-9)+' '+W[2];T.textContent=W[3]}else{L.textContent=Math.ceil(100*(i.now/then-1)-1e-9)+' '+W[4];T.textContent=W[5]}}
s.onchange=pick;r.oninput=go;$('#lab').hidden=false;pick();
"""


def live(plan, order, f, es):
    """The price slider. The same arithmetic as break_even(): the page never guesses how many customers stay."""
    its = [r for r in sorted(order, key=lambda r: -abs(r["total"])) if r["posted"]]
    if not its:
        return "", ""
    first = next((n for n, r in enumerate(its) if r["keep"] < 0), min(range(len(its)), key=lambda n: its[n]["margin"]))
    data = {"items": [{"p": r["posted"], "k": round(r["got"] / r["posted"] * (1 - fee_on_more(plan)), 5), "keep": r["keep"], "now": r["before_work"], "n": round(r["sold"] * f, 3), "tot": round(r["total"] * f), "go": step_up(r["posted"], r["posted"] * 1.04) if r["keep"] >= 0 else step_up(r["posted"], r["posted"] * (r["cost"] - fee_on_more(plan) * r["got"]) / (1 - fee_on_more(plan)) / r["got"]), "step": 5 if r["posted"] < 1000 else 25 if r["posted"] < 5000 else 100} for r in its],
            "words": (["Igual que hoy", "No cubre lo que cuesta", "de cada 100", "ventas que podrías perder y quedar igual", "más por cada 100", "ventas que necesitas para quedar igual"] if es
                      else ["Same as today", "Does not cover its cost", "in 100", "sales you could lose and be no worse off", "more per 100", "sales you would need to be no worse off"])}
    opts = "".join(f'<option value="{n}"{" selected" if n == first else ""}>{E(r["name"])}</option>' for n, r in enumerate(its))
    h = (f'<div class="lab noprint" id="lab" hidden><h2>{"Prueba un precio" if es else "Try a price"}</h2><p>{"Elige un artículo, mueve el precio y mira qué cambia." if es else "Pick an item, move its price and see what changes."}</p><div class="dials">'
         f'<label for="item">{"Artículo" if es else "Item"}<select id="item">{opts}</select></label><label for="price">{"Precio publicado, hoy" if es else "Posted price, now"} <span id="pn"></span> <b id="po"></b><input type="range" id="price"></label></div>'
         f'<div class="res" aria-live="polite"><div><span>{"Te quedaría de cada venta" if es else "You would keep from each sale"}</span><b id="rk"></b></div><div><span>{"Al mes, si vendes lo mismo" if es else "A month, if you sell the same number"}</span><b id="rm"></b></div>'
         f'<div><span>{"Margen de seguridad" if es else "Room for error"}</span><b id="rl"></b><span id="rt"></span></div></div></div>')
    return h, LIVE % json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def build_page(plan):
    es = plan.get("lang") == "es"
    rows = cost_up(plan)
    order, by_hour = ranked(plan, rows)
    unknown, blind = [r for r in rows if not r["known"]], no_time(rows)
    s, f = shop(plan, rows), MONTH / plan["days"]
    todo, wi = moves(plan, rows, es)
    name = plan["business"].get("name") or ("Tu negocio" if es else "Your shop")
    lose = [r for r in order if r["keep"] < 0]
    if not order:
        tone, h, p = "warn", "Todavía no se sabe qué te deja dinero." if es else "Nobody can say yet what makes you money.", "Ninguno de estos artículos tiene costo. Busca la última factura del proveedor." if es else "None of these items has a cost. Find the latest supplier invoice."
    else:
        best = max(order, key=lambda r: r["total"])
        m = dollars(round(best["total"] * f))
        if lose:
            tone = "bad"
            h = (f"{len(lose)} de estos {len(order)} te {'cuesta' if len(lose) == 1 else 'cuestan'} dinero cada vez que {'se vende' if len(lose) == 1 else 'se venden'}." if es else f"{len(lose)} of these {len(order)} {'costs' if len(lose) == 1 else 'cost'} you money every time {'it sells' if len(lose) == 1 else 'they sell'}.")
            p = f"{', '.join(r['name'] for r in lose[:3])}. " + (f"Lo que más deja es {best['name']}: {m} al mes." if es else f"Your best earner is {best['name']}: {m} a month.")
        else:
            tone = "ok"
            h = f"Lo que más te deja es {best['name']}: {m} al mes." if es else f"{best['name']} earns you the most: {m} a month."
            p = "Todos los que tienen costo cubren sus propios gastos." if es else "Every item with a known cost pays its own way."
        if s["after"] is not None and s["after"] < 0:
            tone = "bad" if s["before"] < 0 else "warn" if tone == "ok" else tone
            p += (f" Pero después de pagarte por tus horas, faltan {dollars(-s['after'])} al mes." if es else f" But once you are paid for your hours, the shop is {dollars(-s['after'])} a month short.")
    red_en = "Each tile is one item. Bigger: it leaves more dollars a month. Brighter: you keep more of each sale." + (" Red: it loses money." if lose else "")
    red_es = "Cada cuadro es un artículo. Más grande: deja más dólares al mes. Más brillante: te queda más de cada venta." + (" Rojo: pierde dinero." if lose else "")
    o = [f'<header class="hero {tone}"><div class="in"><div class="top"><span><b>{E(name)}</b> · {"Revisión de márgenes" if es else "Margin Check"}</span><span>{"Ventas de" if es else "Sales over"} {plan["days"]} {"días, llevadas a un mes" if es else "days, shown as a month"}</span></div>', f'<div class="answer {tone}"><h1>{E(h)}</h1><p>{E(p)}</p></div><figure class="stage" style="padding-top:18px">{money_map(order, f, es)}</figure>'
         + (f'<p class="key">{red_es if es else red_en}</p>' if order else "")]
    neg = lambda c: ' class="neg"' if c is not None and c < 0 else ""
    na = "Falta" if es else "Not given"
    rest = (f" (incluye {dollars(s['rest'])} supuestos por tus otras ventas)" if es else f" (includes an assumed {dollars(s['rest'])} from your other sales)") if s["rest"] else ""
    o.append('<div class="figs">'
             f'<div class="fig"><span>{"Lo que dejan estos artículos al mes" if es else "What these items leave a month"}</span><b>{dollars(s["items"])}</b><span>{"después de mercancía, comisiones y trabajo del personal" if es else "after goods, fees and staff work"}</span></div>'
             f'<div class="fig"><span>{"Menos gastos fijos, antes de pagarte" if es else "After fixed bills, before you are paid"}</span><b{neg(s["before"])}>{dollars(s["before"]) if s["before"] is not None else na}</b><span>{(("gastos fijos " if es else "fixed bills ") + dollars(s["overhead"]) + rest) if s["overhead"] is not None else ("dime tus gastos fijos" if es else "tell me your fixed bills")}</span></div>'
             f'<div class="fig"><span>{"Después de pagarte" if es else "After you are paid"}</span><b{neg(s["after"])}>{dollars(s["after"]) if s["after"] is not None else na}</b><span>{(("tu sueldo de reemplazo: " if es else "your replacement pay: ") + dollars(s["pay"])) if s["pay"] is not None else ""}</span></div></div></div></header><main class="in">')
    lab, script = live(plan, order, f, es)
    o.append(lab)
    if todo:
        o.append(f'<h2>{"Qué hacer, máximo tres cosas" if es else "What to do, three things at most"}</h2><ol class="do">' + "".join(f"<li><b>{E(a)}</b>{E(b)}</li>" for a, b in todo) + "</ol>")
        o.append(f'<p class="sum">{"¿Cambias un precio? Cambia el mismo día la etiqueta, el menú, el sitio web y la caja. El precio publicado es el que tienes que cobrar." if es else "Changing a price? Change the tag, the menu, the website and the register on the same day, so every customer pays the price they saw."}</p>')
    if order:
        o.append(steps(s, es))
        o.append(f'<h2>{("Del que más deja por hora al que menos" if by_hour else "Del que más deja al que menos") if es else ("Ranked by what each hour of work brings in" if by_hour else "Ranked by the dollars each one leaves you")}</h2>')
        hd = ["Artículo", "Recibes", "Te cuesta", "Te deja c/u", "Te deja al mes"] if es else ["Item", "You get", "It costs you", "You keep each", "You keep a month"]
        hd[3] += " (margen / recargo)" if es else " (margin / markup)"
        if by_hour:
            hd.insert(4, "Por hora" if es else "Per hour of work")
        used = [(a if not es else b, c) for k, a, b, c in PARTS if any(r[k] for r in order)] + [("Te queda" if es else "You keep", KEEP)]
        o.append('<div class="chips">' + "".join(f'<span><i style="background:{c}"></i>{a}</span>' for a, c in used) + "</div>")
        o.append("<table><tr>" + "".join(f"<th{' class=wide' if by_hour and n == 1 else ''}>{x}</th>" for n, x in enumerate(hd)) + "</tr>")
        for r in order:
            mk = "-" if r["markup"] is None else pct(r['markup'])
            cells = [f'<td style="white-space:normal">{E(r["name"])}</td>', f"<td{' class=wide' if by_hour else ''}>{table_money(r['got'])}</td>", f"<td>{table_money(r['cost'])}{'*' if 'assumed' in r['src'].values() else ''}</td>", f'<td>{table_money(r["keep"])} <small>{pct(r["margin"])} / {mk}</small></td>', f"<td>{dollars(round(r['total'] * f))}</td>"]
            if by_hour:
                cells.insert(4, f"<td>{dollars(r['per_hour']) if r['per_hour'] is not None else '-'}</td>")
            o.append(f'<tr class="has{" bad" if r["keep"] < 0 else ""}">' + "".join(cells) + "</tr>" + mix_row(r, len(cells)))
        o.append("</table>")
    if unknown:
        x = ", ".join(r["name"] for r in unknown)
        o.append(f'<p class="note"><b>{"Costo desconocido, no están en la lista:" if es else "Cost not known, so not ranked:"}</b> {E(x)}.</p>')
    if blind:
        x = ", ".join(r["name"] for r in blind)
        o.append(f'<p class="note"><b>{"Falta el tiempo de trabajo, así que se ven mejor de lo que son:" if es else "Work time not known, so these look better than they are:"}</b> {E(x)}.</p>')
    if wi:
        o.append(f'<section class="noprint"><h2>{"Si cambias el precio" if es else "If you change the price"}</h2><table><tr>' + "".join(f"<th>{x}</th>" for x in (("Artículo", "De, a", "Más por venta", "Hasta dónde aguanta") if es else ("Item", "From, to", "More per sale", "What it can take"))) + "</tr>")
        for b in wi:
            n = "-" if b["lose"] is None else (f"{'puedes perder' if es else 'can lose'} {int(b['lose'] * 100 + 1e-9)} {'de cada 100 ventas' if es else 'in 100 sales'}" if b["to"] >= b["from"] else f"{'necesitas' if es else 'needs'} {-int(-b['need'] * 100 // 1)} {'más por cada 100' if es else 'more per 100 sales'}")
            o.append(f'<tr><td style="white-space:normal">{E(b["item"])}</td><td>{price_words(b["from"])}, {price_words(b["to"])}</td><td>{dollars(b["extra"], abs(b["extra"]) < 100_000, True)}</td><td style="white-space:normal">{n}</td></tr>')
        o.append(f'</table><p class="note">{"Es una cuenta, no un pronóstico: nadie sabe cuántos clientes se quedarán." if es else "This is arithmetic, not a forecast: nobody knows how many customers will stay. Wages are left out here, since staff are usually paid either way."}</p></section>')
    heads = ("Descuento", "Mercancía", "Merma", "Suministros", "Tarjeta", "Trabajo") if es else ("Discount", "Goods", "Waste", "Supplies", "Card fee", "Work")
    o.append(f'<h2>{"Qué hay dentro de cada costo" if es else "What is inside each cost"}</h2><table class="inside"><tr><th>{"Artículo" if es else "Item"}</th>' + "".join(f"<th>{x}</th>" for x in heads) + "</tr>")
    star = lambda r, k: ("?" if r[k] is None else table_money(r[k])) + ("*" if r["src"].get(k) == "assumed" and r[k] is not None else "")
    for r in order + unknown:
        cells = [table_money(r["discount"]) if r["discount"] else "-", star(r, "goods"), "-" if r["kind"] == "service" and not r["waste"] else star(r, "waste") if r["known"] else "?",
                 star(r, "supplies"), star(r, "card"), "?" if r in blind else "-" if not r["minutes"] else star(r, "labor")]
        o.append(f'<tr><td style="white-space:normal">{E(r["name"])}</td>' + "".join(f'<td data-l="{h}">{c}</td>' for h, c in zip(heads, cells)) + "</tr>")
    o.append(f'</table><p class="note"><b>{"* = supuesto, no es un número tuyo. ? = no se sabe. Lo demás es tuyo." if es else "* = assumed, not your number. ? = not known. Everything else is yours."}</b> {E(" ".join(basis(plan, rows, es)))}</p>')
    o.append(f'<footer>{"No es consejo fiscal ni legal: pregunta a tu contador. Hecho con AI Momentum Studio." if es else "Not tax or legal advice: ask your CPA. Made with AI Momentum Studio."}</footer></main>')
    return mf.money_page(("Revisión de márgenes: " if es else "Margin Check: ") + name, "".join(o), "es" if es else "en", script)


def basis(plan, rows, es):
    x, c, l, ow = [], plan["card"], plan["labor"], plan["owner"]
    if c.get("all_in_pct") is None and c.get("rate_pct") is None:
        x.append(f"Tarjeta: {CARD['rate_pct']}% + {round(CARD['per_sale'] * 100)}¢, la tarifa en persona que publica Square (22 de diciembre de 2026)." if es else f"Card fee: {CARD['rate_pct']}% + {round(CARD['per_sale'] * 100)}¢, {CARD['from']} (December 22, 2026).")
    if l.get("employer_extra_pct") is None and (ow.get("wage") is not None or l.get("wage") is not None):
        x.append(f"Al sueldo se le suma {EMPLOYER['pct']}% por impuestos y seguros obligatorios (Oficina de Estadísticas Laborales de EE. UU., septiembre de 2026)." if es else f"Wages carry {EMPLOYER['pct']}% on top for payroll taxes and required insurance (U.S. Bureau of Labor Statistics, service jobs, September 2026).")
    if any(r["kind"] == "service" for r in rows) and l.get("billable_pct"):
        x.append(f"El trabajo se cobra sobre el {l['billable_pct']:g}% de las horas que sí se facturan." if es else f"Service work is costed on the {l['billable_pct']:g}% of paid hours that get billed.")
    if ow.get("wage") is not None and ow.get("hours_per_week") is not None:
        x.append(f"Tu sueldo de reemplazo: {ow['hours_per_week']:g} horas por semana a {dollars(cents(ow['wage']), True)} la hora, más costos de empleador." if es else f"Your replacement pay: {ow['hours_per_week']:g} hours a week at {dollars(cents(ow['wage']), True)} an hour, plus employer costs.")
    if any(r["kind"] == "product" and not r["minutes"] for r in rows):
        x.append("Los sueldos que no son de un artículo van en gastos fijos." if es else "Wages not tied to one item belong in fixed bills.")
    x.append("Los gastos fijos se muestran aparte: un artículo no se juzga por su parte de la renta." if es else "Fixed bills are shown apart: no item is judged by a share of the rent.")
    return x


# ------------------------------------------------------------------------------------------------ commands
def plan_path():
    return FOLDER / "margin.json"


def load_plan():
    p = mf.load_json(plan_path(), 'Start with: margin_check.py new --name "Shop name" --type cafe')
    for k, v in blank().items():
        if k not in p:
            p[k] = v
        elif isinstance(v, dict) and isinstance(p[k], dict):
            for kk, vv in v.items():
                p[k].setdefault(kk, vv)
    p["items"] = [dict(blank_item(i.get("name", "")), **i) for i in p["items"]]
    return p


def cmd_new(a):
    if plan_path().exists() and not a.again:
        sys.exit(f"{plan_path()} is already there. Open it and change it, or add --again to start over (the old one is kept as margin-before.json).")
    if plan_path().exists():
        plan_path().replace(FOLDER / "margin-before.json")
    FOLDER.mkdir(exist_ok=True)
    (FOLDER / ".gitignore").write_text("*\n", encoding="utf-8")
    mf.save_json(plan_path(), blank(a.name, a.type, a.lang))
    print(f"Started {plan_path()}. Nothing in it is assumed.\nNEXT: margin_check.py read FILE ... with a sales report, or margin_check.py sheet, or fill in the answers from the chat")


def cmd_sheet(a):
    plan = load_plan()
    out = FOLDER / "My_Items.csv"
    if out.exists() and not a.again:
        sys.exit(f"{out} is already there and may hold the owner's numbers. Read it, or add --again to make a new one (the old one is kept as My_Items-before.csv).")
    if out.exists():
        out.replace(FOLDER / "My_Items-before.csv")
    f = MONTH / plan["days"] if plan.get("days") else 1
    with open(out, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(SHEET["es" if plan.get("lang") == "es" else "en"])
        for i in plan["items"][:TOP]:
            w.writerow([i["name"], round((i["sold"] or 0) * f) or "", i["price"] or "", i["goods_cost"] if i["goods_cost"] is not None else "", i["supplies"] if i["supplies"] is not None else "", i["minutes"] or ""])
        for _ in range(TOP - len(plan["items"][:TOP])):
            w.writerow([""] * 6)
    print(f"Made {out}. The owner fills in one line for each of their top sellers, leaves blank what they do not know, and saves it as CSV.\nNEXT: margin_check.py read {out}")


def cmd_check(a):
    fix, look = problems(load_plan())
    for x in fix:
        print("FIX " + x)
    for x in look:
        print("LOOK " + x)
    print(f"{len(fix)} FIX, {len(look)} LOOK\nNEXT: " + ("answer the FIX lines with the owner" if fix else "margin_check.py page"))
    sys.exit(1 if fix else 0)


def cmd_page(a):
    plan = load_plan()
    fix, look = problems(plan)
    if fix:
        print("\n".join("FIX " + x for x in fix))
        sys.exit("No page yet: answer the FIX lines first.")
    out = FOLDER / "Margin_Check.html"
    out.write_text(build_page(plan), encoding="utf-8")
    rows = cost_up(plan)
    order, by_hour = ranked(plan, rows)
    f, s = MONTH / plan["days"], shop(plan, rows)
    for n, r in enumerate(order, 1):
        print(f"{n}. {r['name']}: get {dollars(r['got'], True)}, cost {dollars(r['cost'], True)}, keep {dollars(r['keep'], True)} ({pct(r['margin'])} margin, {'-' if r['markup'] is None else pct(r['markup'])} markup), {dollars(round(r['total'] * f))} a month" + (f", {dollars(r['per_hour'])} an hour of work" if by_hour else ""))
    for r in rows:
        if not r["known"]:
            print(f"?. {r['name']}: cost not known")
    todo, _ = moves(plan, rows, False)
    for n, (x, y) in enumerate(todo, 1):
        print(f"  Move {n}. {x} {y}")
    for x in look:
        print("LOOK " + x)
    print(f"Page: {out}")
    print("Studio File, section 27, margin lines:")
    print(f"- **Margins checked** (date · items costed · share of sales with a known cost): [today] · {len(order)} of {len(rows)} · {sum(r['net'] for r in order) / (sum(r['net'] for r in rows) or 1):.0%} of the sales on the list")
    if order:
        print(f"- **Best earners** (item · kept each · kept a month): " + "; ".join(f"{r['name']} · {dollars(r['keep'], True)} · {dollars(round(r['total'] * f))}" for r in sorted(order, key=lambda r: -r['total'])[:3]))
        bad = [r["name"] for r in order if r["keep"] < 0]
        print("- **Costs more than it brings in:** " + (", ".join(bad) or "none of the items checked"))
    print("- **Shop before and after owner pay** (a month): " + (f"{dollars(s['before'])} before, {dollars(s['after'])} after" if s["after"] is not None else "fixed bills not given"))
    print("NEXT: go through the page with the owner and agree which one of the moves they make first")


def cmd_whatif(a):
    plan = load_plan()
    fix, _ = problems(plan)
    if fix:
        sys.exit("Answer the FIX lines first: margin_check.py check")
    hits = [r for r in cost_up(plan) if norm(a.item) in norm(r["name"])]
    exact = [r for r in hits if norm(r["name"]) == norm(a.item)]
    hits = exact or hits
    if len(hits) != 1:
        sys.exit(f"{'No item' if not hits else 'More than one item'} matches \"{a.item}\". Items: " + ", ".join(i["name"] for i in plan["items"]))
    new = money(a.price)
    if not hits[0]["known"]:
        sys.exit(f"The cost of {hits[0]['name']} is not known, so a price change cannot be worked out yet.")
    if not new or new <= 0:
        sys.exit("--price is the new posted price, for example 5.25")
    b = break_even(plan, hits[0], new)
    print(f"{b['item']}: {dollars(b['from'], True)} to {dollars(b['to'], True)}. Each sale leaves {dollars(b['then'], True)} before wages, now {dollars(b['now'], True)}.\n{lose_words(b, False)}")
    if a.keep:
        plan["what_if"] = [w for w in plan["what_if"] if norm(w.get("item")) != norm(b["item"])] + [{"item": b["item"], "price": to_dollars(new)}]
        mf.save_json(plan_path(), plan)
        print("Kept for the page. NEXT: margin_check.py page")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new")
    p.add_argument("--name", default="")
    p.add_argument("--type", default="")
    p.add_argument("--lang", choices=("en", "es"), default="en")
    p.add_argument("--again", action="store_true")
    p = sub.add_parser("read")
    p.add_argument("files", nargs="+")
    p.add_argument("--days", type=int)
    p.add_argument("--yes", action="store_true")
    p.add_argument("--columns", action="append")
    sub.add_parser("sheet").add_argument("--again", action="store_true")
    sub.add_parser("check")
    sub.add_parser("page")
    p = sub.add_parser("whatif")
    p.add_argument("--item", required=True)
    p.add_argument("--price", required=True)
    p.add_argument("--keep", action="store_true", help="show it on the page")
    sub.add_parser("version")
    a = ap.parse_args()
    if a.cmd == "version":
        print(f"Margin Check scripts {VERSION}")
        return
    {"new": cmd_new, "read": cmd_read, "sheet": cmd_sheet, "check": cmd_check, "page": cmd_page, "whatif": cmd_whatif}[a.cmd](a)


if __name__ == "__main__":
    main()
