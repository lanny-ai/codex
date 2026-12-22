#!/usr/bin/env python3
"""Margin Check: a missing cost is never profit, every figure is yours or assumed, the owner's time counts, and a price change
gets a break-even, never a sales forecast.

    PYTHONDONTWRITEBYTECODE=1 python3 -B tests/margincheck/run_tests.py

The fixtures are invented (tests/cashcheck/make_fixtures.py). Answers marked "by hand" were worked out on paper, in the comment
beside them, not taken from the tool.
"""
import ast, csv, json, random, re, shutil, subprocess, sys, tempfile
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SK = ROOT / "skills/buildroom-margin-check"
FIX = Path(__file__).resolve().parent / "fixtures"
MC = SK / "scripts/margin_check.py"
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "scripts"))
import margin_check as mc  # noqa: E402
import money_files as mf  # noqa: E402
sys.path.insert(0, str(ROOT / "tests/cashcheck"))
import make_fixtures  # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"  {str(detail)[:400]}"))


def run(w, *a):
    r = subprocess.run([sys.executable, "-B", str(MC), *map(str, a)], cwd=w, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def start(w, typ="gift shop", *more):
    w.mkdir(exist_ok=True)
    return run(w, "new", "--name", "Test Shop", "--type", typ, "--again", *more)


def plan(w):
    return json.loads((w / "MarginCheck/margin.json").read_text(encoding="utf-8"))


def write(w, p):
    (w / "MarginCheck/margin.json").write_text(json.dumps(p), encoding="utf-8")


def item(name="Soap", **k):
    return dict(mc.blank_item(name), **dict(dict(sold=100, price=10, goods_cost=4, goods_source="yours", waste_pct=20, supplies=.25, minutes=6), **k))


def simple(*items):
    p = mc.blank("Paper Shop", "gift shop")
    p.update(days=30, items=list(items) or [item()], overhead_month=100)
    p["card"] = {"all_in_pct": 3, "source": "yours"}
    p["labor"].update(wage=20, source="yours", employer_extra_pct=10)
    p["owner"] = {"hours_per_week": 40, "wage": 25, "source": "yours"}
    return p


def reading(w):
    d = w / "a"
    start(d)
    rc, out = run(d, "read", FIX / "square-items-detail.csv", FIX / "shopify-products.csv", "--days", "30")
    p = plan(d)
    i = {x["name"]: x for x in p["items"]}
    # by hand: candles 2 - 1 + 3 = 4 sold, 36 - 20 + 60 = 76 in sales
    check("square detail, by hand: a refund takes back both the sale and the count (4 candles, $76)", (i["Candle"]["sold"], i["Candle"]["net_sales"]) == (4, 76.0), i.get("Candle"))
    check("costs are matched by SKU, and leading zeros are kept", i["Candle"]["goods_cost"] == 7.5 and i["Candle"]["price"] == 20, i.get("Candle"))
    check("a cost of 0.00 in an item list is not known, not free", i["Greeting card"]["goods_cost"] is None and "cost not known" in out and "Blank or zero stays unknown" in out, i.get("Greeting card"))
    check("privacy: no customer name is printed or saved", not re.search(r"Pat Example|FAKE", out + json.dumps(p)))
    d = w / "b"
    start(d)
    rc, out = run(d, "read", FIX / "shopify-orders.csv", FIX / "shopify-products.csv", "--days", "30")
    i = {x["name"]: x for x in plan(d)["items"]}
    # by hand: order 1001, 2 candles at 20 with 4 off = 36. Order 1002, 14 + 18 + 14 = 46, half refunded: small mugs 14 and 1 sold, large 9 and 0.5. Order 1003 is void
    check("shopify, by hand: an order discount and a part refund are spread over the lines, and a void order is left out", (i["Candle"]["net_sales"], i["Candle"]["sold"]) == (36.0, 2) and (i["Mug - Small"]["net_sales"], i["Mug - Small"]["sold"]) == (14.0, 1) and (i["Mug - Large"]["net_sales"], i["Mug - Large"]["sold"]) == (9.0, .5) and "voided orders (1)" in out.replace("1 voided orders", "voided orders (1)"), i)
    check("shopify: sizes keep their own cost, from a title that is only on the first line", i["Mug - Small"]["goods_cost"] == 5 and i["Mug - Large"]["goods_cost"] == 6.5, i)
    check("shopify: no email is printed or saved", "@" not in out + json.dumps(plan(d)))
    for name, want in (("lightspeed-r-items.csv", {"Candle": 7.5}), ("lightspeed-x-products.csv", {"Candle": 7.5}), ("clover-items.csv", {"Candle": 7.5})):
        d = w / name[:-4]
        start(d)
        more = []
        if name.startswith("clover"):
            rc, out = run(d, "read", FIX / "square-items-detail.csv", FIX / name)
            check("clover: not confirmed, so it shows lines and waits for the owner", rc == 3 and "you charge $20.00, you pay $7.50" in out and "Never answer for them" in out and plan(d)["items"] == [], out)
            more = ["--yes"]
        rc, out = run(d, "read", FIX / "square-items-detail.csv", FIX / name, *more)
        got = {x["name"]: x["goods_cost"] for x in plan(d)["items"]}
        check(f"{name}: the cost is found, and a blank or 0 is not known", got == {"Candle": 7.5, "Greeting card": None}, got)
    d = w / "cafe"
    start(d, "cafe")
    rc, out = run(d, "read", FIX / "cafe-square-item-sales.csv", FIX / "cafe-square-library.csv", "--days", "35")
    check("square library: not confirmed, so it waits", rc == 3 and plan(d)["items"] == [], out)
    rc, out = run(d, "read", FIX / "cafe-square-item-sales.csv", FIX / "cafe-square-library.csv", "--days", "35", "--yes")
    p = plan(d)
    rows = list(csv.DictReader(open(FIX / "cafe-square-item-sales.csv", encoding="utf-8")))
    m = lambda v: Decimal(v.replace("$", "").replace(",", ""))
    top = sorted((r for r in rows if r["Item Name"] != "Custom Amount"), key=lambda r: -m(r["Net Sales"]))[:10]
    check("cafe: the ten largest by net sales, in order, and the total is the file's", [Decimal(str(x["net_sales"])) for x in p["items"]] == [m(r["Net Sales"]) for r in top] and Decimal(str(p["total_sales"])) == sum(m(r["Net Sales"]) for r in rows), [x["name"] for x in p["items"]])
    check("cafe, by hand: 1,460 lattes less 2 refunded is 1,458", p["items"][0]["name"] == "Latte" and p["items"][0]["sold"] == 1458, p["items"][0])
    check("cafe: two sizes of a latte stay two items with their own costs", {x["name"]: x["goods_cost"] for x in p["items"] if "Latte" in x["name"]} == {"Latte": .62, "Latte (Large)": .81, "Matcha Latte": None}, p["items"])
    check("cafe: the posted price is the menu price, not sales divided by what was kept", next(x for x in p["items"] if x["name"] == "Breakfast Sandwich")["price"] == 8.5)
    check("cafe: sales with no item name are pointed out and not costed", "$188 was rung up with no item name" in out and not any(x["name"] == "Custom Amount" for x in p["items"]))
    rc, out = run(d, "read", FIX / "cafe-square-library.csv")
    check("after one yes the library is remembered", rc == 0 and "ASK: show" not in out, out)
    d = w / "qbo"
    start(d, "auto repair")
    p = plan(d)
    p["items"] = [item("Wiper blades", goods_cost=None, price=None), item("Cabin filter", goods_cost=None), item("Oil change", kind="service", goods_cost=None)]
    write(d, p)
    make_fixtures.workbooks(d)
    rc, out = run(d, "read", "qbo-items.xlsx")
    got = {x["name"]: x["goods_cost"] for x in plan(d)["items"]}
    check("quickbooks workbook: costs fill in items given in the chat; a 0 cost stays not known", got == {"Wiper blades": 14.2, "Cabin filter": None, "Oil change": None} and "1 of 3 items" in out, (got, out))
    d = w / "es"
    start(d, "panaderia", "--lang", "es")
    rc, out = run(d, "read", FIX / "own-sheet-es.csv")
    i = {x["name"]: x for x in plan(d)["items"]}
    check("the owner's sheet, in Spanish with accents and a BOM: last month is 30 days, blanks stay not known", plan(d)["days"] == 30 and i["Concha"]["net_sales"] == 1000 and i["Concha"]["supplies"] == .05 and i["Concha"]["minutes"] == 2 and i["Café de olla"]["goods_cost"] is None and i["Café de olla"]["minutes"] is None, i)
    rc, out = run(d, "sheet")
    head = (d / "MarginCheck/My_Items.csv").read_text(encoding="utf-8-sig").splitlines()
    rc2, out2 = run(d, "sheet")
    check("sheet: it comes with the owner's items filled in, in Spanish, and is never written over", head[0].startswith("Artículo,") and head[2].startswith("Concha,406,2.5") and rc2 != 0 and "already there" in out2, head[:3])
    d = w / "two"
    start(d)
    rc, out = run(d, "read", FIX / "square-items-detail.csv", FIX / "shopify-orders.csv", "--days", "30")
    check("the same item in two sales files: it warns once about counting twice", out.count("LOOK twice") == 1, out)
    (d / "odd.csv").write_text("Was,Menge,Umsatz,Kosten\nSeife,10,100.00,4.00\n")
    rc, out = run(d, "read", "odd.csv")
    rc2, out2 = run(d, "read", "odd.csv", "--columns", "odd.csv:item=0,sold=1,sales=2,cost=3", "--yes")
    check("an unknown list asks which columns, then works", rc == 0 and "FIX file" in out and rc2 == 0 and plan(d)["items"][0]["goods_cost"] == 4, out + out2)


def arithmetic(w):
    # By hand. $10.00. Goods 4.00 with 20% thrown out = 5.00. Bag 0.25. Card 3% = 0.30. 6 minutes at $20 + 10% = 2.20. Cost 7.75, keep 2.25.
    r = mc.cost_up(simple())[0]
    check("by hand: $10.00 costs $7.75 and leaves $2.25", (r["got"], r["waste"], r["card"], r["labor"], r["cost"], r["keep"]) == (1000, 100, 30, 220, 775, 225), r)
    check("by hand: that is a 22.5% margin and a 29% markup, the same dollars", abs(r["margin"] - .225) < 1e-9 and round(r["markup"], 4) == .2903)
    s = mc.shop(simple(), [r])
    # 100 sold in 30 days leave 225, or 228.28 in an average month. Less 100 fixed = 128.28. The owner: 40 h x $27.50 x 30.4375 / 7 = 4,783.04
    check("by hand: a month leaves 228.28, 128.28 after fixed bills, and is 4,654.76 short once the owner is paid", (s["items"], s["before"], s["pay"], s["after"]) == (22828, 12828, 478304, -465476), s)
    b = mc.break_even(simple(), r, 1100)
    # by hand: 0.97 more a sale. Before wages 4.45 is left now, 5.42 after. 1 - 4.45 / 5.42 = 17.9%
    check("by hand: $10 to $11 can lose 17 sales in 100, with wages left out", b["extra"] == 97 and b["now"] == 445 and int(b["lose"] * 100) == 17 and "up to 17 fewer out of every 100" in mc.lose_words(b, False), b)
    b = mc.break_even(simple(), r, 900)     # 4.45 / 3.48 - 1 = 27.9%
    check("by hand: $10 to $9 needs 28 more sales for every 100", "28 more for every 100" in mc.lose_words(b, False), mc.lose_words(b, False))
    p = simple(item(price=100, goods_cost=60, waste_pct=None, supplies=None, minutes=None))
    p["card"] = {"all_in_pct": 0, "source": "yours"}
    b = mc.break_even(p, mc.cost_up(p)[0], 10500)
    check("by hand: 5% up at a 40% margin breaks even at 11.1% fewer", abs(b["lose"] - 5 / 45) < 1e-9, b)
    # service work on billed hours: 60 minutes at $30, 75% billed = $40.00
    p = simple(item("Tune-up", kind="service", minutes=60, goods_cost=0, waste_pct=None, supplies=None, price=90))
    p["labor"].update(wage=30, employer_extra_pct=0, billable_pct=75)
    r = mc.cost_up(p)[0]
    check("by hand: an hour at $30 with 75% billed costs $40, and a service with no materials is still known", r["labor"] == 4000 and r["known"] and r["keep"] == 9000 - 4000 - 270, r)
    p["items"][0]["who"] = "owner"
    r = mc.cost_up(p)[0]
    check("the owner's own work is costed at what they would pay someone else", r["labor"] == round(2500 * 60 / 60 / .75), r)
    # the owner's time is not taken twice: item work goes back in before the owner's whole month comes out
    s = mc.shop(p, [r])
    check("the owner's hours are counted once in the shop's month", s["items"] == round((9000 * 100 - 270 * 100) * 30.4375 / 30), s)
    # the starting guesses
    p = simple()
    p["card"] = mc.blank()["card"]
    p["labor"]["employer_extra_pct"] = None
    r = mc.cost_up(p)[0]
    check("starting guesses are marked assumed: card 2.6% + 15 cents, employer costs 11%", r["card"] == 41 and r["src"]["card"] == "assumed" and r["labor"] == 222 and r["src"]["labor"] == "assumed" and r["src"]["goods"] == "yours", r)
    p["card"].update(rate_pct=2.9, per_sale=.30, average_sale=30, share_on_cards_pct=50, source="yours")    # (0.29 + 0.30 x 10/30) x half = 0.195
    check("by hand: the per-sale charge is shared over the average sale, and cash sales carry no fee", mc.cost_up(p)[0]["card"] == 20 and mc.cost_up(p)[0]["src"]["card"] == "yours", mc.cost_up(p)[0]["card"])
    # unknown is never profit
    p = simple(item("Known"), item("Blank", goods_cost=None), item("Zero", goods_cost=0))
    rows = mc.cost_up(p)
    order, _ = mc.ranked(p, rows)
    check("a blank or zero cost is never ranked, never a margin", [r["name"] for r in order] == ["Known"] and "margin" not in rows[1] and "margin" not in rows[2])
    # rank by dollars, then by the hour
    p = simple(item("Slow", price=100, goods_cost=10, waste_pct=None, minutes=120, sold=10), item("Fast", price=30, goods_cost=5, waste_pct=None, minutes=15, sold=20), item("Shelf", price=20, goods_cost=5, waste_pct=None, minutes=None, sold=5))
    names = lambda: [r["name"] for r in mc.ranked(p, mc.cost_up(p))[0]]
    check("ranked by the dollars left", names() == ["Slow", "Fast", "Shelf"], names())
    p["time_is_the_limit"] = True       # by hand: Slow (100 - 10 - .25 - 3) / 2 h = 43.38 an hour; Fast (30 - 5 - .25 - .90) x 4 = 95.40
    r = {x["name"]: x["per_hour"] for x in mc.cost_up(p)}
    check("by hand: when time is the limit, ranked by the hour ($95.40 before $43.38), and goods with no work after", names() == ["Fast", "Slow", "Shelf"] and r == {"Slow": 4338, "Fast": 9540, "Shelf": None}, (names(), r))
    # 300 made-up shops
    r_, bad = random.Random(9), []
    for n in range(300):
        its = [item(f"i{i}", kind=r_.choice(["product", "service"]), sold=r_.randint(1, 900), price=round(r_.uniform(.5, 400), 2), goods_cost=r_.choice([None, 0, round(r_.uniform(.1, 300), 2)]), waste_pct=r_.choice([None, 0, 5, 30]), supplies=r_.choice([None, .1]),
                    minutes=r_.choice([None, 5, 90]), who=r_.choice(["staff", "owner"])) for i in range(r_.randint(1, 10))]
        p = simple(*its)
        p["labor"]["billable_pct"], p["time_is_the_limit"], p["total_sales"] = r_.choice([50, 100]), r_.choice([None, True, False]), r_.choice([None, 90000])
        if r_.random() < .3:
            p["card"] = mc.blank()["card"]
        rows = mc.cost_up(p)
        ok = all(r["goods"] + r["waste"] + r["supplies"] + r["card"] + r["labor"] == r["cost"] and r["cost"] + r["keep"] == r["got"] for r in rows if r["known"])
        ok &= all((r["known"] or "keep" not in r) for r in rows)
        order, _ = mc.ranked(p, rows)
        todo, wi = mc.moves(p, rows, False)
        text = " ".join(a + " " + b for a, b in todo)
        ok &= len(todo) <= 3 and not re.search(r"(?i)\bdrop it\b|stop selling|surcharge|you will (sell|lose)|customers will", text)
        for b in wi:        # at the break-even number of sales the shop is exactly where it was
            if b["lose"]:
                ok &= abs((1 - b["lose"]) * (b["now"] + (b["to"] - b["from"]) * (next(r["got"] / r["posted"] for r in rows if r["name"] == b["item"])) * (1 - mc.fee_on_more(p))) - b["now"]) < .01
        for r in rows:      # a price said to cover a losing item does cover it
            for a, _ in todo:
                m = re.match(re.escape(r["name"]) + r": raise the posted price from \S+ to \$([\d,.]+\d)", a)
                if m:
                    new = mf.money(m[1])
                    q = json.loads(json.dumps(p))
                    it = next(x for x in q["items"] if x["name"] == r["name"])
                    it["price"], it["net_sales"] = new / 100, None
                    ok &= next(x for x in mc.cost_up(q) if x["name"] == r["name"])["keep"] >= -1
        if not ok:
            bad.append((n, text[:300]))
    check("300 made-up shops: the parts add to the cost, cost and keep add to the price, three moves at most, break-even is level, a raised price covers the cost, nothing says drop it", not bad, bad[:2])


def pages(w):
    start(w / "p")
    d = w / "p"
    p = simple(item("Bar <b>soap</b>"), item("Card holder", goods_cost=None), item("Gift box", price=9, goods_cost=6, minutes=15))
    p["total_sales"] = 5000
    write(d, p)
    rc, out = run(d, "page")
    pg = (d / "MarginCheck/Margin_Check.html").read_text(encoding="utf-8")
    txt = re.sub(r"<style>.*?</style>|<script.*?</script>|<[^>]+>", " ", pg, flags=re.S)
    check("page: a losing item is the headline, with a posted price that covers it", rc == 0 and "1 of these 2 costs you money every time it sells" in txt and re.search(r"Gift box: raise the posted price from \$9 to \$\d+", txt), out)
    check("page: margin and markup side by side, and what is assumed is starred and explained", "(margin / markup)" in txt and "23% / 29%" in txt and "* = assumed, not your number. ? = not known. Everything else is yours." in txt, txt[:1500])
    check("page: an unknown cost is named and not ranked", "Cost not known, so not ranked: Card holder" in re.sub(r"\s+", " ", txt))
    check("page: other sales are an assumption and say so; the shop is shown before and after owner pay", "assumed" in txt and "After fixed bills, before you are paid" in txt and "After you are paid" in txt)
    check("page: a price change comes with the reminder and is called arithmetic, not a forecast", "Change the tag, the menu, the website and the register on the same day" in txt and "not a forecast" in txt)
    check("page: names are shown as text, and the page stands alone", "<b>soap" not in pg and "&lt;b&gt;soap" in pg and not re.search(r'(?:src|href)="|@import|url\((?!#)', pg))
    check("page: prints the Business File's margin lines", all(x in out for x in ("- **Margins checked**", "- **Best earners**", "- **Costs more than it brings in:** Gift box", "- **Shop before and after owner pay**")))
    rc, out = run(d, "whatif", "--item", "bar", "--price", "11", "--keep")
    run(d, "page")
    check("whatif: by part of a name, 17 in 100, and kept for the page", "up to 17 fewer" in out and "$10, $11" in (d / "MarginCheck/Margin_Check.html").read_text(encoding="utf-8"), out)
    rc, out = run(d, "whatif", "--item", "Card holder", "--price", "11")
    check("whatif: refuses when the cost is not known", rc != 0 and "not known" in out, out)
    q = simple(item(goods_cost=None))
    check("nothing costed: it says nobody can say yet", "Nobody can say yet what makes you money" in mc.build_page(q))
    p["lang"] = "es"
    es = mc.build_page(p)
    txt = re.sub(r"<style>.*?</style>|<script.*?</script>|<[^>]+>", " ", es, flags=re.S)
    check("Spanish: the whole page is in Spanish", '<html lang="es">' in es and "Lo que dejan estos artículos al mes" in txt and not re.search(r"\b(price|cost|costs|month|You|fixed|assumed|Work|Goods|keep)\b", txt), re.findall(r"\b(?:price|cost|costs|month|You|fixed|assumed|Work|Goods|keep)\b", txt))
    for n, h in (("English", pg), ("Spanish", es)):
        check(f"{n} page: no em or en dash, no promise", not re.search("[\u2012-\u2015]", h) and not re.search(r"(?i)guarantee|garantiza|you will (get|make|earn)", h))
    # an item nobody gave a work time for must not pass as free to make
    q = simple(item("Latte", minutes=2.5), item("Panini", minutes=None), item("Muffin", minutes=0))
    q["labor"]["wage"] = 15
    q["items"][0]["who"] = "staff"
    h = mc.build_page(q)
    check("work time missing on some products: named on the page and in LOOK, and 0 minutes is an answer", "these look better than they are:</b> Panini." in h and any(x.startswith("work: Panini:") for x in mc.problems(q)[1])
          and mc.no_time(simple(item("A", minutes=None))["items"]) == [], [x[:80] for x in mc.problems(q)[1]])
    # what has to be asked
    fix = lambda q: [x.split(":")[0] for x in mc.problems(q)[0]]
    q = simple()
    q["owner"]["wage"] = None
    check("owner pay has to be asked", fix(q) == ["owner-pay"])
    q = simple(item("Cut", kind="service", goods_cost=None, minutes=None))
    check("a service needs its materials, its minutes and the share of hours billed", sorted(fix(q)) == ["billable", "cost", "minutes"], fix(q))
    q = simple(item(goods_cost=48))
    check("a cost above the price: is it a case?", any("of one, or of a case" in x for x in mc.problems(q)[1]))
    # the fullest page, on a phone and on paper
    if not shutil.which("node"):
        print("SKIP  browser checks: no node")
        return
    import os
    p = simple(*[item(f"A rather long service name {i}", kind="service", price=1234.5, goods_cost=400.25 if i else None, minutes=200, sold=300) for i in range(10)])
    p["labor"]["billable_pct"], p["time_is_the_limit"], p["total_sales"] = 60, True, 9_000_000
    p["what_if"] = [{"item": f"A rather long service name {i}", "price": 1300} for i in range(1, 5)]
    fs = []
    for lang in ("en", "es"):
        p["lang"] = lang
        f = w / f"full-{lang}.html"
        f.write_text(mc.build_page(p), encoding="utf-8")
        fs.append(str(f))
    js = w / "look.cjs"
    js.write_text("""const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const out=[];for(const f of process.argv.slice(2)){for(const w of [360,390,860]){const p=await b.newPage({viewport:{width:w,height:800}});
await p.goto('file://'+f);out.push([w,await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth)]);if(w===860){const x=await p.pdf({preferCSSPageSize:true,printBackground:true});out.push(['pages',(x.toString('latin1').match(/\\/Type\\s*\\/Page\\b(?!s)/g)||[]).length]);}await p.close();}}console.log(JSON.stringify(out));await b.close();})();""")
    r = subprocess.run(["node", str(js), *fs], capture_output=True, text=True, timeout=120, env=dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()))
    if "Cannot find module" in r.stderr:
        print("SKIP  browser checks: no Playwright")
        return
    o = json.loads(r.stdout) if r.returncode == 0 else []
    # the price slider is break_even(): same answer for the same price
    p["lang"] = "en"
    rows = mc.cost_up(p)
    one = next(x for x in rows if x["name"].endswith(" 3"))
    b = mc.break_even(p, one, 130000)
    js.write_text("""const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();const e=[];p.on('pageerror',x=>e.push(x.message));await p.goto('file://'+process.argv[2]);
const r=await p.evaluate(()=>{const s=document.querySelector('#item'),r=document.querySelector('#price');s.value=[...s.options].find(o=>o.text.endsWith(' 3')).value;s.onchange();r.min=0;r.step=1;r.value=130000;r.oninput();return ['#rk','#rl'].map(q=>document.querySelector(q).textContent)});console.log(JSON.stringify([r,e]));await b.close()})()""")
    s = subprocess.run(["node", str(js), fs[0]], capture_output=True, text=True, timeout=60, env=dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip()))
    r2 = json.loads(s.stdout) if s.returncode == 0 else [["", ""], [s.stderr[-300:]]]
    check("browser: the price slider gives break_even's own answer", not r2[1] and r2[0] == [mc.dollars(one["keep"] + b["extra"], True), f"{int(b['lose'] * 100 + 1e-9)} in 100"], (r2, one["keep"] + b["extra"], b["lose"]))
    check("browser: the fullest page never scrolls sideways at phone or desktop width, in either language", o and not any(x[1] is True for x in o), o or r.stderr[-300:])
    check("browser: even the fullest page prints on one Letter sheet", o and [x[1] for x in o if x[0] == "pages"] == [1, 1], o)


def wired():
    rd = lambda p: (ROOT / p).read_text(encoding="utf-8")
    skill, guide = (SK / "SKILL.md").read_text(encoding="utf-8"), rd("connector/guide.html")
    check("skill: named, and answers to the words on the guide", "name: buildroom-margin-check" in skill and '"margin-check","Margin Check","Check my margins"' in guide and all(x in skill for x in ('"am I making money on this,"', '"what should I charge for,"', '"which items make money,"', '"should I raise my prices,"', '"what does this cost me,"')))
    check("skill: lean, and nothing is loaded before the first question", len(skill.split()) < 1500 and skill.index("Start here: one question, before reading anything else") < skill.index("references/"), len(skill.split()))
    check("skill: the rules are in it", all(x in skill for x in ("every figure is marked", "never a perfect margin", "never a prediction", 'Never "drop it" because of rent', "ask which state the shop is in before you say anything else", "raise the posted price a little and leave the fee off", "the tag, the menu, the website and the register on the same day", "Read only: never change a price", "the whole session is in Spanish")))
    check("skill: carries the Business File contract", (SK / "references/business-file-protocol.md").read_text() == rd("shared/business-file-protocol.md") and (SK / "references/business-file-template.md").read_text() == rd("templates/BUILDROOM_BUSINESS_FILE.md"))
    fees = (SK / "references/card-fees-by-state.md").read_text(encoding="utf-8")
    rows = [r for r in fees.splitlines() if re.match(r"\| [A-Z]", r) and not r.startswith("| State")]
    check("card fees: ask the state first, the posted price first, a date, a link on every state, and confirm before acting", fees.index("Ask the state first") < fees.index("The simple way is to raise the posted price") < fees.index("Confirm this with your card processor") and "December 22, 2026" in fees and len(rows) == 10 and all("https://" in r for r in rows)
          and "we have not checked it" in fees and "Sources disagree" in fees, len(rows))
    use = rd("connector/usage.py")
    check("connector: step ids for its report", '"buildroom-margin-check": (("top-ten", "Phase 1")' in use and all(f"## Phase {n}" in skill for n in (1, 2, 3, 4)))
    check("roadmap and docs list it", 'Margin Check (anytime) → "Check my margins"' in rd("skills/buildroom-os/references/roadmap.md") and all("buildroom-margin-check" in rd(p) for p in ("README.md", "rollout/MEMBER-README.md", "rollout/universal/CLAUDE.md"))
          and all("Check my margins" in rd(p) for p in ("rollout/universal/START-HERE.md", "rollout/BuildRoom_OS_Quick_Start.html", "rollout/releases/README.md", "connector/skydive.html")))
    sys.path.insert(0, str(ROOT / "connector"))
    import server
    c = server.Content(ROOT / "skills", ROOT / "rollout/releases/README.md").skills()
    find = lambda q: [x["skill"].split("-", 1)[1] for x in server.find_sessions(q, c, server.alike_groups(), server.need_rules(), skips=server.skip_rules())]
    for q in ("am I making money on this", "what should I charge for", "what should I charge for this haircut", "which items make money", "should I raise my prices", "what does this cost me", "check my margins", "food cost for my menu", "revisa mis márgenes", "¿Debería subir mis precios?"):
        check(f"finder: {q!r} leads to Margin Check", find(q)[:1] == ["margin-check"], find(q))
    for q, want in (("what should I charge", "signature-offer"), ("how much should I charge for coaching", "signature-offer"), ("should I raise my coaching prices", "signature-offer"), ("¿cuánto debo cobrar?", "signature-offer"), ("help me with pricing", "signature-offer")):
        check(f"finder: {q!r} still leads to {want}, with no Margin Check", find(q)[:1] == [want] and "margin-check" not in find(q), find(q))
    for f in sorted((SK / "scripts").glob("*.py")):
        tree = ast.parse(f.read_text(encoding="utf-8"), feature_version=(3, 9))
        used = {n.name.split(".")[0] for x in ast.walk(tree) if isinstance(x, ast.Import) for n in x.names} | {x.module.split(".")[0] for x in ast.walk(tree) if isinstance(x, ast.ImportFrom)}
        check(f"{f.name}: standard library only, never goes online", not used & {"urllib", "http", "socket", "requests", "subprocess", "ssl", "openpyxl", "pandas"}, used)
    text = "".join(p.read_text(encoding="utf-8") for p in [SK / "SKILL.md", *(SK / "references").glob("[cm]*.md")])
    check("what the member hears: no em or en dash, no promise, no other automation tool named", not re.search("[\u2012-\u2015]", text) and not re.search(r"(?i)we guarantee|n8n|zapier", text))
    check("the starting guesses carry their source and date", all(x in text for x in ("2.6% + 15 cents, read December 22, 2026", "$2.08 on wages of $18.36")) and round(2.08 / 18.36 * 100) == mc.EMPLOYER["pct"])
    check("the fixtures say they are invented", "invented" in (FIX / "README.txt").read_text())


def main():
    w = Path(tempfile.mkdtemp())
    try:
        for f in (reading, arithmetic, pages):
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
