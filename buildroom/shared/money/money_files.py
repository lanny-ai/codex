#!/usr/bin/env python3
"""Money files: the shared reader behind Cash Check and Margin Check. Not run on its own.

Reads a CSV or XLSX export with nothing to install: finds the header under title rows, reads dates and money the way banks
and registers write them, and hides personal data. A blank is never a zero: money() gives None for a blank and 0 for "0.00".
Amounts are whole cents everywhere, so sums are exact. Standard library only; nothing goes online.

The shared source is shared/money/money_files.py. build-skills.sh copies it into each skill that uses it.
"""
import csv, html, io, json, re, sys, unicodedata, zipfile
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from xml.etree import ElementTree

VERSION = "1.0"
MAX_BYTES = 25_000_000      # one export
MAX_UNZIPPED = 250_000_000  # one workbook, opened
SCAN = 25                   # rows searched for the header


class Unreadable(Exception):
    """A file that cannot be read, with a reason the owner can act on."""


# ------------------------------------------------------------------------------------------------ money
def money(v):
    """Cents as a whole number, or None when the cell is blank or not an amount. "$1,234.50", "-$70.00", "(70.00)",
    "70.00-", "70.00 DR". A comma that is not a thousands comma ("12,50") is not guessed at: it gives None."""
    if v is None or isinstance(v, bool):
        return None
    s = str(v).strip().replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-").replace("\u00a0", " ")
    if not s:
        return None
    neg = False
    m = re.fullmatch(r"\((.*)\)", s)
    if m:
        neg, s = True, m.group(1).strip()
    m = re.search(r"\s*\b(CR|DR)\.?$", s, re.I)
    if m:
        neg ^= m.group(1).upper() == "DR"
        s = s[:m.start()]
    s = re.sub(r"(?i)\bUSD\b|\bUS(?=\$)|[$\s]", "", s)
    if s.endswith("-"):
        neg, s = not neg, s[:-1]
    if s.startswith("-"):
        neg, s = not neg, s[1:]
    s = s.lstrip("+")
    if not re.fullmatch(r"(?:\d{1,3}(?:,\d{3})+|\d+)?(?:\.\d*)?(?:[eE][+-]?\d+)?", s) or not re.search(r"\d", s):
        return None
    try:
        c = int((Decimal(s.replace(",", "")) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    except InvalidOperation:
        return None
    return -c if neg else c


def number(v):
    """A plain count such as "1,204" or "3.5", or None."""
    c = money(v)
    if c is None:
        return None
    return float(Decimal(re.sub(r"[^\d.eE]", "", str(v)) or "0")) * (-1 if c < 0 else 1)


def dollars(c, cents=False, sign=False):
    """1234567 -> "$12,346". Whole dollars unless cents is asked for."""
    if c is None:
        return "?"
    a = Decimal(abs(c)) / 100
    t = f"{a:,.2f}" if cents else f"{a.quantize(Decimal(1), rounding=ROUND_HALF_UP):,}"
    zero = not re.search(r"[1-9]", t)
    return ("-" if c < 0 and not zero else "+" if sign and c > 0 and not zero else "") + "$" + t


# ------------------------------------------------------------------------------------------------ dates
MON = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def _parts(v):
    """("ymd", y, m, d) when the order is certain, ("?", a, b, y) for 03/04/2026, or None."""
    s = str(v).strip() if v is not None else ""
    m = re.match(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)", s)
    if m:
        return ("ymd", int(m[1]), int(m[2]), int(m[3]))
    m = re.match(r"(\d{1,2})[-\s]([A-Za-z]{3})[A-Za-z]*\.?[-\s,]+(\d{2,4})(?!\d)", s)
    if m and m[2].lower() in MON:
        return ("ymd", _year(m[3]), MON[m[2].lower()], int(m[1]))
    m = re.match(r"(?:[A-Za-z]{3,9},\s*)?([A-Za-z]{3})[A-Za-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})(?!\d)", s)
    if m and m[1].lower() in MON:
        return ("ymd", int(m[3]), MON[m[1].lower()], int(m[2]))
    m = re.match(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4}|\d{2})(?!\d)", s)
    if m:
        return ("?", int(m[1]), int(m[2]), _year(m[3]))
    m = re.fullmatch(r"(20\d{2})(\d{2})(\d{2})", s)
    return ("ymd", int(m[1]), int(m[2]), int(m[3])) if m else None


def _year(y):
    return int(y) + 2000 if len(str(y)) == 2 else int(y)


def day_first(values):
    """True when the column can only be day/month/year: a first number over 12, and never a second one over 12."""
    p = [x for x in map(_parts, values) if x and x[0] == "?"]
    return any(x[1] > 12 for x in p) and not any(x[2] > 12 for x in p)


def day(v, dayfirst=False):
    """A date, or None. Month first (US) unless the whole column shows otherwise."""
    p = _parts(v)
    if not p:
        return None
    y, m, d = (p[1], p[2], p[3]) if p[0] == "ymd" else (p[3], p[2], p[1]) if dayfirst else (p[3], p[1], p[2])
    try:
        return date(y, m, d)
    except ValueError:
        return None


# ------------------------------------------------------------------------------------------------ privacy
_NAMED = re.compile(r"(?i)\b(zelle|venmo|cash ?app|paypal|wire|p2p|payment|transfer|xfer|check|ck)\b(.*?)\b(to|from)\b\s+(?!your\b|my\b|chk\b|sav\b|checking\b|savings\b|acct\b|account\b|card\b|x+\b)(.+)$")


def mask(text, limit=60):
    """A description with every run of three or more digits, email, phone number and named person taken out."""
    s = re.sub(r"\s+", " ", str(text or "")).strip()
    s = re.sub(r"\S+@\S+", "[email]", s)
    s = re.sub(r"(?i)\b(INDN|IND NAME|NAME|ORIG|BENEFICIARY)\s*[:=]\s*.*?(?=\s+(?:CO ID|DES|ID|TRACE|SEC|PPD|CCD)\b|$)", r"\1:[name]", s)
    m = _NAMED.search(s)
    if m and re.search(r"(?i)zelle|venmo|cash ?app|p2p|wire", s):
        s = s[:m.start(4)] + "[name]"
    s = re.sub(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b", "[phone]", s)
    s = re.sub(r"[xX*#\u2022]*\d(?:[\d-]*\d)?", lambda m: "###" if len(re.sub(r"\D", "", m[0])) >= 3 else m[0], s)
    return s[:limit].strip()


NOISE = set("""ach debit credit pos purchase purchases card visa mastercard checkcard recurring payment payments pmt online web des id co ppd ccd
    indn name authorized on the inc llc corp company transaction electronic withdrawal withdrawals deposit autopay bill billpay pay to from ref trace sec
    conf confirmation dbt crd check""".split())


def payee(text):
    """The few words that say who a payment is with, the same from one month to the next. No digits, no person's name."""
    s = re.sub(r"\[[a-z]+\]|#+", " ", mask(text, 200)).lower()
    s = re.sub(r"[^a-z&' ]+", " ", s)
    w = list(dict.fromkeys(x for x in s.split() if len(x) > 1 and x not in NOISE))
    return " ".join(w[:3]) or re.sub(r"[^a-z ]+", " ", s).strip()[:30] or "unnamed"


# ------------------------------------------------------------------------------------------------ files to rows
def _decode(b):
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return b.decode("utf-16")
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252", errors="replace")


def _csv_rows(text):
    text = text.replace("\x00", "")
    best = None
    for d in ",\t;|":
        try:
            rows = list(csv.reader(io.StringIO(text), delimiter=d))
        except csv.Error:
            continue
        widths = [len(r) for r in rows[:200] if any(c.strip() for c in r)]
        usual = max(set(widths), key=lambda w: (widths.count(w), w)) if widths else 0
        score = (usual > 1, widths.count(usual) * usual if usual > 1 else 0)
        if best is None or score > best[0]:
            best = (score, rows)
    return best[1] if best else []


_NS = re.compile(r"\{[^}]*\}")
_DATE_FMT = {14, 15, 16, 17, 22, 27, 28, 29, 30, 31, 34, 35, 36, 45, 46, 47, 50, 51, 52, 53, 54, 55, 56, 57, 58}


def _xml(z, name):
    b = z.read(name)
    if b"<!DOCTYPE" in b[:2000] or b"<!ENTITY" in b:
        raise Unreadable("the workbook holds something a spreadsheet export never has, so it was not opened")
    return ElementTree.fromstring(b)


def _tag(e):
    return _NS.sub("", e.tag)


def _xlsx_tables(path):
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise Unreadable("the file is not a real .xlsx workbook. Open it in your spreadsheet app and save it as CSV")
    with z:
        if sum(i.file_size for i in z.infolist()) > MAX_UNZIPPED:
            raise Unreadable("the workbook is too large. Save the one tab you need as CSV")
        names = set(z.namelist())
        if "xl/workbook.xml" not in names:
            raise Unreadable("the workbook has no sheets that can be read. Save it as CSV")
        shared = []
        if "xl/sharedStrings.xml" in names:
            shared = ["".join(t.text or "" for t in si.iter() if _tag(t) == "t") for si in _xml(z, "xl/sharedStrings.xml") if _tag(si) == "si"]
        dated = set()
        if "xl/styles.xml" in names:
            st = _xml(z, "xl/styles.xml")
            own = {int(f.get("numFmtId")): f.get("formatCode", "") for f in st.iter() if _tag(f) == "numFmt"}
            for x in st:
                if _tag(x) == "cellXfs":
                    for i, xf in enumerate(x):
                        n = int(xf.get("numFmtId") or 0)
                        code = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", own.get(n, "")).lower()
                        if n in _DATE_FMT or (n in own and re.search(r"[dy]", code)):
                            dated.add(i)
        wb = _xml(z, "xl/workbook.xml")
        base = date(1904, 1, 1) if any(_tag(e) == "workbookPr" and e.get("date1904") in ("1", "true") for e in wb.iter()) else date(1899, 12, 30)
        rels = {}
        if "xl/_rels/workbook.xml.rels" in names:
            rels = {r.get("Id"): r.get("Target", "") for r in _xml(z, "xl/_rels/workbook.xml.rels")}
        out = []
        for sh in (e for e in wb.iter() if _tag(e) == "sheet"):
            rid = next((v for k, v in sh.attrib.items() if _NS.sub("", k) == "id"), None)
            t = rels.get(rid, "").lstrip("/")
            t = t if t.startswith("xl/") else "xl/" + t
            if t in names:
                out.append((sh.get("name") or "Sheet", _sheet_rows(_xml(z, t), shared, dated, base)))
        return out


def _sheet_rows(root, shared, dated, base):
    rows = []
    for r in (e for e in root.iter() if _tag(e) == "row"):
        at = int(r.get("r") or len(rows) + 1)
        if at > 200_000:
            break
        while len(rows) < at - 1:
            rows.append([])
        cells = []
        for c in r:
            if _tag(c) != "c":
                continue
            m = re.match(r"([A-Z]+)", c.get("r") or "")
            col = len(cells)
            if m:
                col = 0
                for ch in m[1]:
                    col = col * 26 + ord(ch) - 64
                col -= 1
            if col > 500:
                continue
            while len(cells) <= col:
                cells.append("")
            v = next((x.text or "" for x in c if _tag(x) == "v"), "")
            t = c.get("t")
            if t == "s":
                v = shared[int(v)] if v.isdigit() and int(v) < len(shared) else ""
            elif t == "inlineStr":
                v = "".join(x.text or "" for x in c.iter() if _tag(x) == "t")
            elif t == "e":
                v = ""
            elif t in (None, "n") and v and int(c.get("s") or 0) in dated:
                try:
                    v = (base + timedelta(days=int(float(v)))).isoformat()
                except (ValueError, OverflowError):
                    pass
            elif t in (None, "n") and re.fullmatch(r"-?\d+\.\d{6,}", v):
                v = str(Decimal(v).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))   # 12.500000000000002
            cells[col] = v
        rows.append(cells)
    return rows


def tables(path):
    """[(tab name, rows)] for a CSV or XLSX export. Raises Unreadable with what to do instead."""
    p = Path(path)
    if not p.is_file():
        raise Unreadable("there is no file by that name")
    if p.stat().st_size > MAX_BYTES:
        raise Unreadable("the file is over 25 MB. Export a shorter date range")
    head = p.read_bytes()[:8]
    if head[:4] == b"%PDF":
        raise Unreadable("this is a PDF. Download the CSV or Excel version from the same page instead")
    if head[:4] == b"\xd0\xcf\x11\xe0":
        raise Unreadable("this is the old .xls format. Open it in your spreadsheet app and save it as CSV or .xlsx")
    if head[:2] == b"PK":
        t = _xlsx_tables(p)
    else:
        text = _decode(p.read_bytes())
        if re.match(r"\s*<(!doctype|html|table)", text, re.I):
            raise Unreadable("this is a web page saved with a spreadsheet's name. Open it in your spreadsheet app and save it as CSV")
        t = [(p.stem, _csv_rows(text))]
    t = [(n, r) for n, r in t if any(any(str(c).strip() for c in x) for x in r)]
    if not t:
        raise Unreadable("the file is empty")
    return t


# ------------------------------------------------------------------------------------------------ headers
def norm(h):
    s = unicodedata.normalize("NFKD", str(h or "").lower())
    return re.sub(r"[^a-z0-9#]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def header(rows, needs):
    """(row number, [normalized names]) of the first row in the first SCAN that holds every name in one of the sets in
    needs, or None. Matching is by name, never by position, so added or reordered columns are fine."""
    for i, r in enumerate(rows[:SCAN]):
        names = [norm(c) for c in r]
        if any(all(any(n in names for n in (want if isinstance(want, tuple) else (want,))) for want in need) for need in needs):
            return i, names
    return None


def col(names, *wanted):
    """The first column with one of these names (in the order asked), or None. A repeated name gives the first one."""
    for w in wanted:
        if w in names:
            return names.index(w)
    return None


def cell(row, i):
    return str(row[i]).strip() if i is not None and i < len(row) and row[i] is not None else ""


TOTAL_ROW = re.compile(r"(?i)^\s*(grand )?totals?\b|^\s*total for\b|\b(beginning|starting|opening|ending|closing) balance\b|^\s*sub-?total\b")


# ------------------------------------------------------------------------------------------------ small helpers both tools use
E = lambda s: html.escape(str(s if s is not None else ""), quote=True)
MONTHS = {"en": "January February March April May June July August September October November December".split(),
          "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()}
DAYS = {"en": "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(),
        "es": "lunes martes mi\u00e9rcoles jueves viernes s\u00e1bado domingo".split()}


def say_date(d, lang="en", weekday=False, short=False, year=False):
    m = MONTHS[lang][d.month - 1]
    if lang == "es":
        t = f"{d.day} {m[:3]}" if short else f"{d.day} de {m}" + (f" de {d.year}" if year else "")
        return f"{DAYS['es'][d.weekday()]} {t}" if weekday else t
    t = f"{m[:3] if short else m} {d.day}" + (f", {d.year}" if year and not short else "")
    return f"{DAYS['en'][d.weekday()]}, {t}" if weekday else t


def load_json(path, what):
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        sys.exit(f"There is no {path} yet. {what}")
    except (OSError, ValueError) as e:
        sys.exit(f"Cannot read {path}: {e}")
    if not isinstance(d, dict):
        sys.exit(f"{path} is not what this tool writes. {what}")
    return d


def save_json(path, d):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(p)


CSS = """
:root{--ink:#111827;--ink2:#374151;--mute:#5b6475;--line:#dfe3ec;--navy:#0b1020;--paper:#f6f7fb;--orange:#c2410c;--bar:#2a78d6;--bad:#b42318;--badbg:#fdecea;--ok:#1b6e3c;--okbg:#e8f5ec;--warn:#8a5a00;--warnbg:#fff4dc}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:400 17px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:860px;margin:0 auto;padding:22px 16px 40px}
.top{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;color:var(--mute);font-size:14.5px;margin-bottom:12px}
.answer{border-radius:14px;padding:18px 20px;border:1px solid var(--line);background:#fff;border-left:8px solid var(--ok)}
.answer.bad{border-left-color:var(--bad)}.answer.warn{border-left-color:#d99a00}
.answer h1{font-size:clamp(23px,4.6vw,31px);line-height:1.2;margin:0 0 6px;letter-spacing:-.01em}.answer p{margin:0;font-size:17.5px;color:var(--ink2)}
.rough{display:inline-block;background:var(--warnbg);color:var(--warn);font-weight:700;border-radius:8px;padding:5px 11px;margin:0 0 12px;font-size:15px}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:14px 0}
.tile{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 14px}.tile b{display:block;font-size:25px;line-height:1.15;margin:3px 0}.tile span{color:var(--mute);font-size:14.5px;display:block;line-height:1.35}
h2{font-size:20px;margin:22px 0 8px}ol.do{margin:0;padding:0;list-style:none;counter-reset:n}
ol.do li{counter-increment:n;background:#fff;border:1px solid var(--line);border-radius:12px;padding:11px 14px 11px 50px;margin:0 0 8px;position:relative}
ol.do li:before{content:counter(n);position:absolute;left:13px;top:12px;width:26px;height:26px;border-radius:50%;background:var(--navy);color:#fff;font-weight:700;font-size:15px;text-align:center;line-height:26px}
ol.do b{display:block}.sum{background:#fff;border:1px dashed #b9c1d3;border-radius:12px;padding:10px 14px;margin:0}
table{border-collapse:collapse;width:100%;background:#fff;border:1px solid var(--line);font-size:15px}th,td{padding:6px 9px;text-align:right;border-bottom:1px solid #edf0f6;white-space:nowrap}
th{color:var(--mute);font-weight:600;font-size:13.5px;vertical-align:bottom;white-space:normal}th:first-child,td:first-child{text-align:left}tr:last-child td{border-bottom:0}
tr.bad td{background:var(--badbg)}tr.bad td:last-child{font-weight:700;color:var(--bad)}
td small{color:var(--mute);margin-left:6px;font-size:.88em}
.note{color:var(--mute);font-size:14.5px;margin:8px 0 0}ul.plain{margin:6px 0 0;padding-left:20px;font-size:15px;color:var(--ink2)}ul.plain li{margin:3px 0}
.tag{display:inline-block;font-size:12.5px;font-weight:700;border-radius:6px;padding:1px 7px;background:#eef1f7;color:#445}.tag.guess{background:var(--warnbg);color:var(--warn)}.tag.none{background:var(--badbg);color:var(--bad)}
svg{display:block;width:100%;max-width:640px;margin:0 auto;height:auto}.chart{background:#fff;border:1px solid var(--line);border-radius:12px;padding:10px 10px 6px}
footer{color:var(--mute);font-size:13.5px;margin-top:18px}
@media(max-width:560px){body{font-size:16px}main{padding:14px 12px 30px}.tiles{grid-template-columns:1fr;gap:8px}.tile{display:grid;grid-template-columns:1fr auto;align-items:center;column-gap:10px}.tile b{grid-row:1/3;grid-column:2;font-size:23px;margin:0}th,td{padding:6px 4px;font-size:13px}th{font-size:12px}td small{display:block;margin:0}.wide{display:none}}
@media(max-width:430px){th,td{padding:6px 3px;font-size:12px}th{font-size:11px}}
@page{size:letter;margin:.4in .5in}
@media print{body{background:#fff;font-size:9.5pt;line-height:1.3;-webkit-print-color-adjust:exact;print-color-adjust:exact}main{max-width:none;padding:0;zoom:.85}.answer{padding:7px 12px}.answer h1{font-size:15.5pt;margin-bottom:2px}.answer p{font-size:10pt}
.top{margin-bottom:5px;font-size:9pt}.tiles{margin:6px 0;gap:6px;grid-template-columns:repeat(3,1fr)}.tile{padding:5px 9px;display:block}.tile b{font-size:14pt;margin:1px 0}.tile span{font-size:8.5pt}h2{font-size:11pt;margin:7px 0 3px}ol.do li{padding:3px 9px 3px 33px;margin-bottom:3px;break-inside:avoid}ol.do b{display:inline;margin-right:5px}
ol.do li:before{left:8px;top:4px;width:17px;height:17px;line-height:17px;font-size:8.5pt}table{font-size:8.7pt}th,td{padding:1.6px 7px}th{font-size:8.2pt}.note,ul.plain,footer{font-size:8.2pt;margin-top:3px}ul.plain{padding:0;list-style:none}ul.plain li{display:inline;margin:0 4px 0 0}.chart{padding:3px 8px}.chart svg{height:1in}.rough{margin-bottom:5px;font-size:9pt;padding:2px 8px}.sum{padding:4px 10px}.wide{display:table-cell}.noprint{display:none}footer{margin-top:5px}}
"""


def page(title, body, lang="en"):
    return (f'<!doctype html>\n<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{E(title)}</title><style>{CSS}</style></head><body><main>{body}</main></body></html>\n')
