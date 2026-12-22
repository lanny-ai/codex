#!/usr/bin/env python3
"""Writes the fixture files for Cash Check and Margin Check. Every shop, person, payee, account number and amount here is
invented. Run it only to change the fixtures; the tests read the files it wrote.

    python3 -B tests/cashcheck/make_fixtures.py
"""
import csv, io, random, zipfile
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "fixtures"
MARGIN = HERE.parent / "margincheck" / "fixtures"
D = timedelta(days=1)


def w(path, rows, enc="utf-8", eol="\r\n", quote=csv.QUOTE_MINIMAL):
    b = io.StringIO()
    csv.writer(b, lineterminator=eol, quoting=quote).writerows(rows)
    path.write_bytes(b.getvalue().encode(enc))


def m(c, dollar=False):
    s = f"{abs(c) / 100:,.2f}" if dollar else f"{abs(c) / 100:.2f}"
    return ("-" if c < 0 else "") + ("$" if dollar else "") + s


# ---------------------------------------------------------------- the repair shop: a messy Chase-style checking file, newest first
def repair():
    r = random.Random(41)
    rows, d = [], date(2026, 9, 21)
    while d <= date(2026, 12, 18):
        if d.weekday() < 5:
            rows.append((d, r.randint(62000, 118000), "BANKCARD 8841 MTOT DEP 554120998877 PINERIDGE AUTO"))
            rows.append((d, -18900, "SUMMITBRIDGE FUNDING DAILY ACH 77120045"))
            if d.weekday() in (1, 3):
                rows.append((d, -r.randint(38000, 76000), "PARTSWAY DISTRIBUTING #4417"))
            if r.random() < .35:
                rows.append((d, -r.randint(900, 9000), r.choice(["SHELL OIL 57444120", "HARBOR TOOLS 220", "COFFEE STOP 118", "UNIFORM SVC 9921"])))
        if d.weekday() == 4 and (d - date(2026, 9, 25)).days % 14 == 0:
            rows.append((d, -r.randint(338000, 349000), "GUSTO PAYROLL 6675 DES:PAYROLL ID:883120 INDN:PINERIDGE AUTO LLC CO ID:9138864001"))
            rows.append((d, -r.randint(88000, 91000), "GUSTO TAX 6675 DES:TAX ID:883121 INDN:PINERIDGE AUTO LLC CO ID:9138864001"))
        if d.day == 1:
            rows.append((d, -310000, "ONLINE PAYMENT TO MILL ROAD PROPERTIES RENT"))
        if d.day == 12:
            rows.append((d, -41250, "HARTFORD INSURANCE PREM 40019283"))
        if d.day == 20:
            rows.append((d, -28840 - r.randint(0, 4000), "CITY ELECTRIC UTILITY WEB PMT"))
        d += D
    rows += [(date(2026, 10, 14), 45000, "Zelle payment from DANA EXAMPLE 21998341120"), (date(2026, 10, 28), -60000, "Zelle payment to ALEX SAMPLE 22107734001"),
             (date(2026, 11, 6), -120000, "Online Transfer to SAV ...4410 transaction#: 23011228890"), (date(2026, 11, 16), -485000, "NORTHSIDE LIFT AND EQUIPMENT INV 20931"),
             (date(2026, 10, 20), -2450, "COFFEE STOP 118"), (date(2026, 10, 20), -2450, "COFFEE STOP 118"), (date(2026, 9, 22), 1500000, "SUMMITBRIDGE FUNDING ADVANCE PROCEEDS")]
    rows.sort(key=lambda x: x[0])
    bal, out = 684311, []
    for d, a, t in rows:
        bal += a
        out.append(["CREDIT" if a > 0 else "DEBIT", d.strftime("%m/%d/%Y"), t, m(a), "ACH_CREDIT" if a > 0 else "ACH_DEBIT", m(bal), "", ""])
    out.reverse()
    w(OUT / "repair-chase-checking.csv", [["Details", "Posting Date", "Description", "Amount", "Type", "Balance", "Check or Slip #"]] + out)
    return out


# ---------------------------------------------------------------- the cafe: Square transactions, item sales and library
MENU = [("Latte", "Regular", "LAT-R", "Coffee", 525, 1460, 62), ("Latte", "Large", "LAT-L", "Coffee", 600, 640, 81), ("Drip Coffee", "Regular", "00123", "Coffee", 325, 1510, 34),
        ("Breakfast Sandwich", "Regular", "BSAND", "Food", 850, 610, 412), ("Avocado Toast", "Regular", "AVO", "Food", 975, 288, 505), ("Blueberry Muffin", "Regular", "MUF-B", "Bakery", 395, 720, 145),
        ("Croissant", "Regular", "CRO", "Bakery", 425, 655, 188), ("Cold Brew", "Regular", "CB", "Coffee", 495, 402, 58), ("Matcha Latte", "Regular", "MAT", "Coffee", 625, 233, None),
        ("Turkey Panini", "Regular", "PAN-T", "Food", 1150, 201, 520), ("House Granola Bag", "12 oz", "GRAN", "Retail", 1100, 41, 0), ("Kids Hot Chocolate", "Regular", "KHC", "Coffee", 375, 118, 49)]


def cafe():
    head = ("Date,Time,Time Zone,Gross Sales,Discounts,Service Charges,Net Sales,Gift Card Sales,Tax,Tip,Partial Refunds,Total Collected,Source,Card,Card Entry Methods,Cash,Square Gift Card,Other Tender,"
            "Other Tender Type,Tender Note,Fees,Net Total,Transaction ID,Payment ID,Card Brand,PAN Suffix,Device Name,Staff Name,Staff ID,Details,Description,Event Type,Location,Dining Option,Customer ID,Customer Name,"
            "Deposit ID,Deposit Date,Transaction Status").split(",")
    r, rows, n = random.Random(7), [], 0
    d, last = date(2026, 11, 16), date(2026, 12, 20)
    while d <= last:
        for _ in range(r.randint(16, 24) + (6 if d.weekday() >= 5 else 0)):      # each line stands for a group of checks, to keep the file small
            n += 1
            g = r.randint(2800, 6900)
            off = -round(g * .1) if r.random() < .08 else 0
            net = g + off
            tax, tip = round(net * .0825), round(net * .12) if r.random() < .6 else 0
            tot = net + tax + tip
            cash = r.random() < .12
            fee = 0 if cash else -(round(tot * .026) + 15 * 4)
            ev = "Payment"
            if r.random() < .012:
                g, off, net, tax, tip, tot, fee, ev = -g, -off, -net, -tax, 0, -net - tax, 0, "Refund"
            dep = d + D
            row = dict.fromkeys(head, "")
            row.update({"Date": d.isoformat(), "Time": f"{r.randint(7, 15):02d}:{r.randint(0, 59):02d}:10", "Time Zone": "Central Time (US & Canada)", "Gross Sales": m(g, True), "Discounts": m(off, True), "Service Charges": "$0.00", "Net Sales": m(net, True),
                        "Gift Card Sales": "$0.00", "Tax": m(tax, True), "Tip": m(tip, True), "Partial Refunds": "$0.00", "Total Collected": m(tot, True), "Source": "Point of Sale", "Card": m(0 if cash else tot, True), "Cash": m(tot if cash else 0, True),
                        "Fees": m(fee, True), "Net Total": m(tot + fee, True), "Transaction ID": f"FAKE{n:06d}", "Payment ID": f"FAKEP{n:06d}", "Card Brand": "" if cash else "Visa", "PAN Suffix": "" if cash else f"{r.randint(0, 9999):04d}",
                        "Staff Name": "Sam Sample", "Staff ID": "S-1", "Description": "Latte (Regular),\nCroissant" if n % 9 == 0 else "Latte (Regular)", "Event Type": ev, "Location": "Juniper Street Cafe (invented)", "Customer Name": "Pat Example" if n % 11 == 0 else "",
                        "Deposit ID": "" if cash or dep > last else f"DEP{dep:%m%d}", "Deposit Date": "" if cash or dep > last else dep.isoformat(), "Transaction Status": "Complete"})
            rows.append([row[h] for h in head])
        d += D
    rows.reverse()
    w(OUT / "cafe-square-transactions.csv", [head] + rows)
    s = [["Item Name", "Item Variation", "SKU", "Category", "Items Sold", "Gross Sales", "Items Refunded", "Refunds", "Discounts & Comps", "Net Sales", "Tax", "Unit", "Units Sold", "Units Refunded"]]
    lib = [["Token", "Item Name", "Variation Name", "SKU", "Description", "Category", "Price", "Default Unit Cost", "Default Vendor Name"]]
    for i, (name, var, sku, cat, price, sold, cost) in enumerate(MENU):
        gross, off, back = price * sold, -round(price * sold * .03), 2 if i % 3 == 0 else 0
        ref = -price * back
        net = gross + off + ref
        s.append([name, var, sku, cat, str(sold), m(gross, True), str(back), m(ref, True), m(off, True), m(net, True), m(round(net * .0825), True), "", str(sold), str(back)])
        lib.append([f"TOK{i:03d}", name, var, sku, "", cat, m(price, True), "" if cost is None else m(cost, True), "Example Supply Co"])
    s.append(["Custom Amount", "", "", "Uncategorized", "22", "$188.00", "0", "$0.00", "$0.00", "$188.00", "$15.51", "", "22", "0"])
    w(MARGIN / "cafe-square-item-sales.csv", s)
    w(MARGIN / "cafe-square-library.csv", lib)


# ---------------------------------------------------------------- small messy files, each with an answer that can be added up by hand
def small():
    w(OUT / "bofa-preamble.csv", [["Description", "", "Summary Amt."], ["Beginning balance as of 11/01/2026", "", "1,000.00"], ["Total credits", "", "900.00"], ["Total debits", "", "-450.25"], ["Ending balance as of 11/30/2026", "", "1,449.75"], [],
        ["Date", "Description", "Amount", "Running Bal."], ["11/01/2026", "Beginning balance as of 11/01/2026", "", "1,000.00"], ["11/03/2026", "SQUARE INC DES:SQ261103 ID:T2098", "500.00", "1,500.00"], ["11/05/2026", "CITY WATER 00912", "-50.25", "1,449.75"],
        ["11/12/2026", "SQUARE INC DES:SQ261112 ID:T2099", "400.00", "1,849.75"], ["11/20/2026", "CHECK 1187", "-400.00", "1,449.75"]])
    w(OUT / "wells-no-header.csv", [["11/20/2026", "-400.00", "*", "1187", "CHECK # 1187"], ["11/12/2026", "400.00", "*", "", "SQUARE INC 261112 T2099"], ["11/05/2026", "-50.25", "*", "", "CITY WATER 00912"], ["11/03/2026", "500.00", "*", "", "SQUARE INC 261103 T2098"]], quote=csv.QUOTE_ALL)
    w(OUT / "capital-one-360.csv", [["Account Number", "Transaction Description", "Transaction Date", "Transaction Type", "Transaction Amount", "Balance"], ["4410", "Withdrawal from CITY WATER 00912", "11/20/26", "Debit", "50.25", "849.75"], ["4410", "Deposit from SQUARE INC", "11/12/26", "Credit", "400", "900"],
        ["4410", "Check paid 1187", "11/05/26", "Debit", "500", "500"], ["4410", "Deposit from SQUARE INC", "11/03/26", "Credit", "600", "1000"]])
    w(OUT / "capital-one-card.csv", [["Transaction Date", "Posted Date", "Card No.", "Description", "Category", "Debit", "Credit"], ["2026-11-20", "2026-11-21", "7788", "PAPER GOODS CO", "Merchandise", "120.50", ""], ["2026-11-15", "2026-11-15", "7788", "CAPITAL ONE MOBILE PYMT", "Payment/Credit", "", "300.00"],
        ["2026-11-02", "2026-11-03", "7788", "PAPER GOODS CO REFUND", "Merchandise", "", "20.00"], ["2026-11-01", "2026-11-02", "7788", "SYRUP SUPPLY", "Merchandise", "80.00", ""]])
    w(OUT / "card-positive-purchases.csv", [["Date", "Description", "Card Builder", "Account #", "Amount"], ["11/21/2026", "PAPER GOODS CO", "PAT EXAMPLE", "-11009", "120.50"], ["11/15/2026", "AUTOPAY PAYMENT - THANK YOU", "PAT EXAMPLE", "-11009", "-300.00"], ["11/03/2026", "SYRUP SUPPLY", "PAT EXAMPLE", "-11009", "80.00"]])
    w(OUT / "credit-union-bom.csv", [["Transaction ID", "Posting Date", "Transaction Type", "Amount Debit", "Amount Credit", "Description", "Balance", "Memo"], ["9001", "3-Nov-2026", "Credit", "", "$1,200.00", "MERCHANT DEP 5541", "$2,200.00", ""], ["9002", "Nov 5, 2026", "Debit", "$75.10", "", "GAS CO 112233", "$2,124.90", ""],
        ["9003", "2026-11-09T14:22:00-06:00", "Debit", "(24.90)", "", "CARD FEE", "$2,100.00", ""], ["9004", "11/30/2026", "Credit", "0.00", "0.00", "ADVICE OF ZERO ITEM", "$2,100.00", ""], ["9005", "11/30/2026", "Debit", "", "", "NOTE WITH NO AMOUNT", "$2,100.00", ""]], enc="utf-8-sig")
    # two downloads of one account that overlap, with a genuine repeat inside each
    h = ["Date", "Description", "Amount", "Balance"]
    a = [["11/01/2026", "MERCHANT DEP", "300.00", "1300.00"], ["11/02/2026", "ICE CO", "-40.00", "1260.00"], ["11/02/2026", "ICE CO", "-40.00", "1220.00"], ["11/03/2026", "MERCHANT DEP", "280.00", "1500.00"]]
    b = [["11/02/2026", "ICE CO", "-40.00", "1260.00"], ["11/02/2026", "ICE CO", "-40.00", "1220.00"], ["11/03/2026", "MERCHANT DEP", "280.00", "1500.00"], ["11/04/2026", "MERCHANT DEP", "310.00", "1810.00"], ["11/05/2026", "ONLINE TRANSFER TO SAVINGS 4410", "-500.00", "1310.00"]]
    w(OUT / "overlap-a.csv", [h] + a)
    w(OUT / "overlap-b.csv", [h] + b)
    w(OUT / "savings.csv", [["Date", "Description", "Withdrawals", "Deposits", "Balance"], ["11/05/2026", "TRANSFER FROM CHECKING 9911", "", "500.00", "2500.00"], ["11/30/2026", "INTEREST PAID", "", "1.10", "2501.10"], ["11/30/2026", "TRANSFER TO CHECKING 0001", "25.00", "", "2476.10"], ["11/30/2026", "FEE", "2.00", "", "2474.10"]])
    w(OUT / "cut-off.csv", [["Date", "Description", "Amount"]] + [[f"11/{1 + i % 30:02d}/2026", "MERCHANT DEP" if i % 2 else "ICE CO", "12.00" if i % 2 else "-5.00"] for i in range(1000)])
    w(OUT / "day-first.csv", [["Date", "Description", "Amount", "Balance"], ["03/11/2026", "MERCHANT DEP", "100.00", "1100.00"], ["14/11/2026", "ICE CO", "-30.00", "1070.00"], ["25/11/2026", "MERCHANT DEP", "90.00", "1160.00"], ["28/11/2026", "ICE CO", "-10.00", "1150.00"]])
    w(OUT / "unknown-columns.csv", [["Wann", "Wieviel", "Wer"], ["x", "y", "z"]])
    w(OUT / "qbo-ar-aging.csv", [["A/R Aging Summary"], ["Pineridge Auto (invented)"], ["As of December 18, 2026"], [], ["Customer", "CURRENT", "1 - 30", "31 - 60", "61 - 90", "91 AND OVER", "Total"], ["Dana Example", "1,200.00", "300.00", "", "", "", "1,500.00"], ["Example Fleet Co", "", "", "2,150.00", "", "400.00", "2,550.00"],
        ["Alex Sample", "", "-50.00", "", "", "", "-50.00"], ["TOTAL", "$1,200.00", "$250.00", "$2,150.00", "$0.00", "$400.00", "$4,000.00"], [], ["Friday, December 18, 2026 02:11 PM GMT-6"]])
    w(OUT / "qbo-pnl.csv", [["Profit and Loss"], ["Pineridge Auto (invented)"], ["October - November, 2026"], [], ["Distribution account", "October 2026", "November 2026", "Total"], ["Income"], ["Repair income", "20,000.00", "22,000.00", "42,000.00"], ["Total for Income", "$20,000.00", "$22,000.00", "$42,000.00"], ["Cost of Goods Sold"], ["Parts", "6,000.00", "6,400.00", "12,400.00"],
        ["Total for Cost of Goods Sold", "$6,000.00", "$6,400.00", "$12,400.00"], ["Gross Profit", "$14,000.00", "$15,600.00", "$29,600.00"], ["Expenses"], ["Rent", "3,100.00", "3,100.00", "6,200.00"], ["Software subscriptions", "180.00", "180.00", "360.00"], ["Total for Expenses", "$3,280.00", "$3,280.00", "$6,560.00"], ["Net Income", "$10,720.00", "$12,320.00", "$23,040.00"], [], ["Accrual Basis Friday, December 18, 2026"]])


def xlsx(path, sheets):
    """A small real workbook: shared strings, a date style, and numbers with the tails a spreadsheet leaves."""
    strings, body = [], []
    for name, rows in sheets:
        o = []
        for i, r in enumerate(rows, 1):
            cs = []
            for j, v in enumerate(r):
                ref = f"{chr(65 + j)}{i}"
                if v is None:
                    continue
                if isinstance(v, date):
                    cs.append(f'<c r="{ref}" s="1"><v>{(v - date(1899, 12, 30)).days}</v></c>')
                elif isinstance(v, (int, float)):
                    cs.append(f'<c r="{ref}"><v>{v!r}</v></c>')
                else:
                    if v not in strings:
                        strings.append(v)
                    cs.append(f'<c r="{ref}" t="s"><v>{strings.index(v)}</v></c>')
            o.append(f'<row r="{i}">{"".join(cs)}</row>')
        body.append(f'<?xml version="1.0"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{"".join(o)}</sheetData></worksheet>')
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;")
    files = {"xl/workbook.xml": f'<?xml version="1.0"?><workbook {ns}><sheets>' + "".join(f'<sheet name="{esc(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in enumerate(sheets, 1)) + "</sheets></workbook>",
             "xl/_rels/workbook.xml.rels": '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="x" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + "</Relationships>",
             "xl/styles.xml": '<?xml version="1.0"?><styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><cellXfs><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs></styleSheet>',
             "xl/sharedStrings.xml": f'<?xml version="1.0"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">' + "".join(f"<si><t>{esc(s)}</t></si>" for s in strings) + "</sst>"}
    files.update({f"xl/worksheets/sheet{i}.xml": b for i, b in enumerate(body, 1)})
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, t in files.items():
            z.writestr(zipfile.ZipInfo(n, (2026, 12, 22, 0, 0, 0)), t)


def workbooks(where):
    """Real little .xlsx files, made fresh by each test run (the Studio build takes text files only)."""
    where = Path(where)
    xlsx(where / "bank.xlsx", [("Notes", [["Made up for a test"]]), ("Activity", [["Example Bank (invented)"], [], ["Date", "Description", "Amount", "Balance"], [date(2026, 11, 3), "MERCHANT DEP", 512.5, 1512.5], [date(2026, 11, 9), "ICE CO", -12.500000000000002, 1500], [date(2026, 11, 12), "MERCHANT DEP", 100, 1600], [date(2026, 11, 20), "RENT", -600, 1000]])])
    xlsx(where / "qbo-items.xlsx", [("Product List", [["Product/Service List"], ["Pineridge Auto (invented)"], [], ["Product/Service", "Type", "Memo/Description", "Sales Price", "Purchase Price", "Cost", "Qty on hand"], ["Oil change", "Service", "", 79, None, None, None], ["Wiper blades", "Inventory", "", 32, 14.2, 14.2, 20], ["Cabin filter", "Inventory", "", 38, None, 0, 6]])])


def margin_small():
    w(MARGIN / "square-items-detail.csv", [["Date", "Time", "Time Zone", "Category", "Item", "Qty", "Price Point Name", "SKU", "Modifiers Applied", "Gross Sales", "Discounts", "Net Sales", "Tax", "Transaction ID", "Payment ID", "Event Type", "Customer Name"],
        ["2026-11-02", "10:00:00", "Central Time (US & Canada)", "Gifts", "Candle", "2.0", "Regular", "00042", "", "$40.00", "-$4.00", "$36.00", "$2.97", "FAKE1", "P1", "Payment", "Pat Example"], ["2026-11-03", "10:00:00", "Central Time (US & Canada)", "Gifts", "Candle", "-1.0", "Regular", "00042", "", "-$20.00", "$0.00", "-$20.00", "-$1.65", "FAKE2", "P2", "Refund", ""],
        ["2026-11-04", "10:00:00", "Central Time (US & Canada)", "Gifts", "Candle", "3.0", "Regular", "00042", "", "$60.00", "$0.00", "$60.00", "$4.95", "FAKE3", "P3", "Payment", ""], ["2026-11-04", "11:00:00", "Central Time (US & Canada)", "Gifts", "Greeting card", "5.0", "Regular", "00007", "", "$25.00", "$0.00", "$25.00", "$2.06", "FAKE4", "P4", "Payment", ""]])
    w(MARGIN / "shopify-products.csv", [["Title", "URL handle", "Vendor", "Status", "SKU", "Option1 name", "Option1 value", "Price", "Cost per item"], ["Candle", "candle", "Example Wax", "active", "00042", "Title", "Default Title", "20.00", "7.50"], ["Mug", "mug", "Example Clay", "active", "MUG-S", "Size", "Small", "14.00", "5.00"], ["", "mug", "", "", "MUG-L", "Size", "Large", "18.00", "6.50"], ["Greeting card", "greeting-card", "", "active", "00007", "Title", "Default Title", "5.00", "0.00"]])
    w(MARGIN / "shopify-orders.csv", [["Name", "Email", "Financial Status", "Paid at", "Subtotal", "Shipping", "Taxes", "Total", "Discount Code", "Discount Amount", "Created at", "Lineitem quantity", "Lineitem name", "Lineitem price", "Lineitem sku", "Lineitem discount", "Refunded Amount", "Phone", "Phone"],
        ["#1001", "pat@example.com", "paid", "2026-11-02 10:00:00 -0600", "36.00", "0.00", "0.00", "36.00", "TEN", "4.00", "2026-11-02 10:00:00 -0600", "2", "Candle", "20.00", "00042", "0.00", "0.00", "", ""], ["#1002", "alex@example.com", "partially_refunded", "2026-11-03 10:00:00 -0600", "46.00", "0.00", "0.00", "46.00", "", "0.00", "2026-11-03 10:00:00 -0600", "1", "Mug - Small", "14.00", "MUG-S", "0.00", "23.00", "", ""],
        ["#1002", "alex@example.com", "", "", "", "", "", "", "", "", "", "1", "Mug - Large", "18.00", "MUG-L", "0.00", "", "", ""], ["#1002", "alex@example.com", "", "", "", "", "", "", "", "", "", "1", "Mug - Small", "14.00", "MUG-S", "0.00", "", "", ""], ["#1003", "", "voided", "", "20.00", "0.00", "0.00", "20.00", "", "0.00", "2026-11-04 10:00:00 -0600", "1", "Candle", "20.00", "00042", "0.00", "0.00", "", ""]])
    w(MARGIN / "clover-items.csv", [["Clover ID", "Name", "Alternate Name", "Price", "Price Type", "Price Unit", "Tax Rates", "Cost", "Product Code", "SKU", "Modifier Groups", "Quantity", "Printer Labels", "Hidden", "Non-revenue item"], ["C1", "Candle", "", "20.00", "Fixed", "", "Default", "7.5", "", "00042", "", "12", "", "No", "No"], ["C2", "Mug", "", "", "Variable", "", "Default", "", "", "", "", "4", "", "No", "No"]])
    w(MARGIN / "lightspeed-r-items.csv", [["System ID", "UPC", "Custom SKU", "Item", "Vendor cost", "Default Cost", "Default - Price", "MSRP", "Category", "Main St - Quantity on Hand"], ["210000000001", "", "00042", "Candle", "7.5", "7.5", "20", "22", "Gifts", "12"], ["210000000002", "", "00007", "Greeting card", "", "0", "5", "", "Cards", "80"]])
    w(MARGIN / "lightspeed-x-products.csv", [["id", "handle", "sku", "name", "variant_option_one_value", "supply_price", "retail_price", "active", "inventory_Main"], ["x1", "candle", "00042", "Candle", "", "7.50", "20.00", "1", "12"], ["x2", "card", "00007", "Greeting card", "", "", "5.00", "1", "80"]])
    w(MARGIN / "own-sheet-es.csv", [["Artículo", "Vendidos el mes pasado", "Precio", "Lo que pagas por él", "Bolsas vasos y suministros c/u", "Minutos de trabajo c/u"], ["Concha", "400", "2.50", "0.80", "0.05", "2"], ["Café de olla", "300", "3.75", "", "0.20", ""]], enc="utf-8-sig")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    MARGIN.mkdir(exist_ok=True)
    for f in (repair, cafe, small, margin_small):
        f()
    for p in (OUT, MARGIN):
        (p / "README.txt").write_text("Every shop, person, payee, account number and amount in these files is invented for the tests.\nMade by tests/cashcheck/make_fixtures.py. No real export was used.\n", encoding="utf-8")
    print("fixtures written")
