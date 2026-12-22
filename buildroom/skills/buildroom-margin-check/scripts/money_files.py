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
:root{--bg:#070a14;--bg2:#0b1020;--ink:#f3f6ff;--ink2:#c3cce4;--mute:#8f9bbb;--line:rgba(160,180,230,.16);--glass:rgba(150,175,240,.065);--cyan:#5ce1ff;--gold:#ffc46b;--red:#ff6b61;--mint:#4df0b4;--tone:var(--mint)}
*{box-sizing:border-box;min-width:0}html{-webkit-text-size-adjust:100%;background:var(--bg)}
body{margin:0;background:var(--bg);color:var(--ink);font:400 17px/1.5 "Inter","SF Pro Text",-apple-system,"Segoe UI Variable Text","Segoe UI",system-ui,Roboto,Arial,sans-serif;font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased;overflow-x:clip}
h1,h2,.fig b,.res b,.do b,.tl b{font-family:"Inter Display","Inter Tight","SF Pro Display",-apple-system,"Segoe UI Variable Display","Segoe UI",system-ui,Roboto,Arial,sans-serif}
.bad{--tone:var(--red)}.warn{--tone:var(--gold)}.ok{--tone:var(--mint)}
.hero{position:relative;overflow:hidden;background:radial-gradient(70% 90% at 82% -10%,color-mix(in srgb,var(--tone) 30%,transparent),transparent 70%),radial-gradient(60% 80% at 0% 0%,rgba(92,120,255,.24),transparent 70%),var(--bg2)}
.in{max-width:1120px;margin:0 auto;padding:0 max(4vw,18px)}
.top{display:flex;justify-content:space-between;gap:6px 16px;flex-wrap:wrap;color:var(--ink2);font-size:15px;padding:22px 0 0}.top b{color:var(--ink)}
.rough{display:inline-block;border:1px solid var(--gold);color:var(--gold);font-weight:600;border-radius:99px;padding:5px 14px;margin:18px 0 0;font-size:15px}
.answer{padding:clamp(26px,5vw,54px) 0 6px;max-width:900px}
.answer h1{font-size:clamp(34px,6.4vw,68px);font-weight:700;line-height:1.02;letter-spacing:-.035em;margin:0 0 16px;text-wrap:balance}
.answer p{margin:0;font-size:clamp(17px,2vw,20px);line-height:1.5;color:var(--ink2);max-width:66ch}
.stage{margin:0;position:relative}.stage svg{display:block;width:100%;height:auto}.n{display:none!important}
.stage .area,.stage .edge{transition:d .25s}.key{color:var(--mute);font-size:14.5px;margin:0;padding:10px 0 18px}
.figs{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid var(--line);border-bottom:1px solid var(--line)}
.fig{padding:20px 22px 20px 0}.fig+.fig{border-left:1px solid var(--line);padding-left:22px}
.fig span{color:var(--mute);font-size:14.5px;line-height:1.4;display:block}.fig b{overflow-wrap:anywhere;display:block;font-size:clamp(28px,4.2vw,46px);font-weight:650;line-height:1.1;letter-spacing:-.03em;margin:4px 0}.fig b.neg{color:var(--red)}
h2{font-size:clamp(24px,3.2vw,34px);font-weight:680;letter-spacing:-.025em;line-height:1.12;margin:clamp(38px,5vw,60px) 0 16px}
.lab{border:1px solid rgba(92,225,255,.32);border-radius:22px;padding:clamp(18px,2.6vw,28px);margin-top:30px;background:linear-gradient(140deg,rgba(92,225,255,.12),rgba(120,110,255,.08) 55%,transparent),var(--bg2);box-shadow:0 24px 70px -30px rgba(92,225,255,.45)}
.lab h2{margin:0 0 4px;font-size:clamp(21px,2.6vw,27px)}.lab>p{color:var(--ink2);margin:0 0 16px}
.dials{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr));gap:18px 34px}
.dials label{display:block;font-size:16px;color:var(--ink2)}.dials label b{float:right;color:var(--cyan);font-weight:650}
input[type=range]{-webkit-appearance:none;appearance:none;width:100%;height:44px;background:transparent;margin:0;cursor:pointer}
input[type=range]::-webkit-slider-runnable-track{height:6px;border-radius:9px;background:linear-gradient(90deg,#5b6cff,var(--cyan))}input[type=range]::-moz-range-track{height:6px;border-radius:9px;background:linear-gradient(90deg,#5b6cff,var(--cyan))}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:26px;height:26px;margin-top:-10px;border-radius:50%;background:#fff;box-shadow:0 0 0 6px rgba(92,225,255,.25),0 0 22px var(--cyan)}input[type=range]::-moz-range-thumb{width:26px;height:26px;border:0;border-radius:50%;background:#fff;box-shadow:0 0 0 6px rgba(92,225,255,.25)}
select{font:600 17px/1.2 inherit;width:100%;min-height:48px;border-radius:12px;border:1px solid var(--line);background:#121a33;color:var(--ink);padding:0 14px;margin-top:8px;font-family:inherit}
:focus-visible{outline:3px solid var(--cyan);outline-offset:3px;border-radius:8px}
.res{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,190px),1fr));gap:14px 28px;border-top:1px solid var(--line);margin-top:14px;padding-top:16px}.res span{display:block;color:var(--mute);font-size:14.5px}.res b{font-size:30px;font-weight:650;letter-spacing:-.025em;line-height:1.15}.res b.neg{color:var(--red)}
ol.do{margin:0;padding:0;list-style:none;counter-reset:n;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:14px}@media(min-width:960px){ol.do:has(>li:nth-child(3):last-child){grid-template-columns:repeat(3,1fr)}}
ol.do li{counter-increment:n;background:linear-gradient(160deg,rgba(150,175,240,.12),rgba(150,175,240,.035));border:1px solid var(--line);border-radius:20px;padding:20px 22px 20px 74px;position:relative;color:var(--ink2)}
ol.do b{display:block;color:var(--ink);font-size:21px;font-weight:660;line-height:1.2;letter-spacing:-.015em;margin-bottom:6px}
ol.do li:before{content:counter(n);position:absolute;left:22px;top:14px;font-size:44px;font-weight:700;line-height:1;letter-spacing:-.05em;color:transparent;background:linear-gradient(180deg,#fff,var(--cyan));-webkit-background-clip:text;background-clip:text}
.sum{border-left:0;background:var(--glass);border-radius:16px;padding:16px 20px;margin:14px 0 0;color:var(--ink2)}.sum b{color:var(--ink)}
.wrapx{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:15.5px}th,td{text-align:right;padding:10px 8px;border-bottom:1px solid var(--line);white-space:nowrap}th{color:var(--mute);font-weight:500;font-size:14px;white-space:normal;vertical-align:bottom}th:first-child,td:first-child{text-align:left;padding-left:0}td:last-child,th:last-child{padding-right:0}
tr.bad td{color:#ffb3ad}tr.bad td:last-child{color:var(--red);font-weight:700}td small{color:var(--mute);font-size:13.5px;margin-left:6px}
.note{color:var(--mute);font-size:15px;margin:10px 0 0}ul.plain{margin:0;padding:0;list-style:none;columns:2 380px;column-gap:40px;color:var(--ink2);font-size:15.5px}ul.plain li{break-inside:avoid;padding:8px 0;border-bottom:1px solid var(--line)}
footer{color:var(--mute);font-size:14.5px;padding:34px 0 48px}footer b{color:var(--ink2);font-weight:600}
.map{position:relative;width:100%;overflow:hidden;border-radius:22px}.map.w{aspect-ratio:1120/440}.map.n{aspect-ratio:360/480}
.t{position:absolute;padding:3px}.t>div{height:100%;border-radius:14px;padding:12px 14px;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between;color:#fff;box-shadow:inset 0 1px 0 rgba(255,255,255,.28)}
.t span{font-size:15px;line-height:1.2;font-weight:560}.t b{display:block;font-size:clamp(19px,2.3vw,30px);letter-spacing:-.03em;line-height:1.05;font-weight:680}.t.big b{font-size:clamp(34px,5vw,62px)}.t.big span{font-size:19px}.t i{font-style:normal;white-space:nowrap;font-size:14px;opacity:.92}
.t.s>div{padding:7px 8px;border-radius:10px}.t.s span{font-size:12.5px;overflow-wrap:anywhere}.t.s b{font-size:17px}.t .one{font-size:12px;white-space:nowrap;margin:auto 0}.tl{display:grid;gap:10px}.tl div.r{display:grid;grid-template-columns:minmax(0,250px) minmax(0,1fr);gap:4px 20px;align-items:center;color:var(--ink2)}.tl .bar{height:58px;position:relative}.tl .bar i{position:absolute;top:0;bottom:0;border-radius:12px}.tl .bar b{position:absolute;top:50%;transform:translateY(-50%);font-size:25px;font-weight:660;letter-spacing:-.025em;white-space:nowrap}
.mix td{padding:0 0 14px!important}.mixbar{display:flex;gap:2px;height:14px;border-radius:7px;overflow:hidden}.mixbar i{display:block}tr.has td{border-bottom:0}
.chips{display:flex;flex-wrap:wrap;gap:6px 18px;color:var(--ink2);font-size:14.5px;margin:0 0 10px}.chips i{display:inline-block;width:12px;height:12px;border-radius:4px;margin-right:7px;vertical-align:-1px}
.dots{display:grid;grid-template-columns:minmax(84px,190px) repeat(13,minmax(0,1fr));align-items:stretch;font-size:15px;color:var(--ink2)}.dots>*{min-height:46px;display:flex;align-items:center;border-bottom:1px solid var(--line)}.dots .d{justify-content:center;font-size:12.5px;color:var(--mute);min-height:30px}.dots i{border-radius:50%;display:block;background:radial-gradient(circle at 35% 30%,#fff,var(--cyan) 45%,#4a62ff);flex:none}.dots .a i{background:radial-gradient(circle at 35% 30%,#ffe3e0,var(--red) 50%,#a11f3a)}.dots .bad{background:rgba(255,107,97,.13)}
@media screen{html{color-scheme:dark}}.p{display:none!important}
@media(prefers-reduced-motion:no-preference){.edge.go{stroke-dasharray:1;animation:go 1.6s ease-out}.glow{animation:gl 3s ease-in-out infinite}@keyframes go{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}@keyframes gl{50%{opacity:.35}}}
@media screen and (max-width:700px){.inside,.inside tbody{display:block}.inside tr{display:grid;grid-template-columns:repeat(3,1fr);gap:2px 12px;padding:12px 0;border-bottom:1px solid var(--line)}.inside tr:first-child{display:none}.inside td{border:0;padding:3px 0;text-align:left;font-size:15px}.inside td:first-child{grid-column:1/-1;font-weight:600;font-size:16px}.inside td:before{content:attr(data-l);display:block;color:var(--mute);font-size:12.5px}body{font-size:16.5px}.w{display:none!important}.n{display:block!important}svg.n{display:block!important}.figs{grid-template-columns:1fr}.fig,.fig+.fig{border-left:0;padding:14px 0;display:grid;grid-template-columns:1fr auto;column-gap:14px;align-items:center}.fig+.fig{border-top:1px solid var(--line)}.fig b{grid-row:1/3;grid-column:2;font-size:29px}.wide{display:none}th,td{padding:9px 4px;font-size:13.5px}th{font-size:12.5px}td small{display:block;margin:0;font-size:12.5px}ol.do li{padding:18px 18px 18px 62px}ol.do li:before{left:18px;font-size:38px}.tl div.r{grid-template-columns:1fr}.tl .bar{height:46px}.tl .bar b{font-size:21px}.dots{font-size:13px}.dots .skip{font-size:0}.dots .d{overflow:visible;white-space:nowrap}.t>div{padding:9px 10px;border-radius:11px}.t span{font-size:13.5px}.t i{font-size:12.5px}.t.big span{font-size:16px}}
@page{size:letter;margin:.32in .42in}
@media print{html{color-scheme:light}:root{--ink:#0b1020;--ink2:#2b3550;--mute:#566180;--line:#dbe1ef;--glass:#f1f4fb;--red:#c22a1f;--cyan:#1769c4}html,body{background:#fff}body{font-size:8.6pt;line-height:1.28;-webkit-print-color-adjust:exact;print-color-adjust:exact;zoom:.875}.in{max-width:none;padding:0}
.hero{--ink:#fff;--ink2:#d5dcf0;--mute:#aab5d3;--red:#ff8a80;--cyan:#5ce1ff;--line:rgba(160,180,230,.2);color:#fff;border-radius:14px}.hero .in{padding:0 18px}.top{padding:9px 0 0;font-size:8.5pt}.answer{padding:9px 0 2px;max-width:none}.answer h1{font-size:21pt;margin-bottom:4px}.answer p{font-size:9.6pt;max-width:none}.rough{margin-top:5px;font-size:8.5pt;padding:1px 10px}
.p{display:block!important}svg.w,.n{display:none!important}.map.w{display:block!important}.key{padding:3px 0 6px;font-size:8pt}.figs{grid-template-columns:repeat(3,1fr)}.fig,.fig+.fig{display:block;padding:5px 10px 5px 0;border-top:0}.fig+.fig{border-left:1px solid var(--line);padding-left:10px}.fig b{font-size:16pt;margin:0}.fig span{font-size:8pt}
.noprint,.lab{display:none!important}h2{font-size:12pt;margin:8px 0 4px}ol.do{grid-template-columns:1fr 1fr;gap:5px}ol.do li{padding:5px 9px 5px 32px;border-radius:9px;background:#f6f8fd;break-inside:avoid}ol.do b{font-size:9.4pt;margin:0}ol.do li:before{left:10px;top:6px;font-size:15pt;background:none;color:#1769c4}.sum{padding:5px 10px;margin-top:5px;border-radius:8px}
table{font-size:8.2pt}th,td{padding:1.5px 6px}th{font-size:7.8pt}tr.bad td{color:#7d1d16}td small{display:inline;font-size:7.8pt}.wide{display:table-cell}.note,ul.plain{font-size:7.8pt;margin-top:3px}ul.plain{columns:auto}ul.plain li{display:inline;border:0;padding:0;margin-right:4px}footer{font-size:7.8pt;padding:5px 0 0}
.map.w{aspect-ratio:auto;height:1.5in}.t{padding:1.5px}.t>div{padding:5px 8px;border-radius:7px}.t span,.t i,.t.big span{font-size:8pt}.t b{font-size:12pt}.t.big b{font-size:20pt}.flow,.mix,.chips,.t.s i{display:none!important}.t.s b{font-size:10pt}tr.has td{border-bottom:1px solid var(--line)}}
"""


def page(title, body, lang="en", script=""):
    """One file that stands alone: nothing is fetched, and with scripts off everything but the sliders still works."""
    return (f'<!doctype html>\n<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{E(title)}</title><style>{CSS}</style></head><body>{body}' + (f'<script type="module">{script}</script>' if script else "") + '</body></html>\n')
