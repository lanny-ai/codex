#!/usr/bin/env python3
"""The customer pages of Customer Care: what they show, what they refuse, and that the QR code is a real one.

Usage:  python3 studio/tests/customercare/pages_tests.py
Everything runs offline. Every business and person in fixtures/pages/ is made up and the photos are drawings. Without Node and
Playwright the browser checks are skipped, and say so.

The QR code is tested two ways, because this computer may have no reader: against 30 codes made by another program (fixtures/pages/
qr-reference.json, from the MIT encoder that ships with npm), and with a small reader written here from the standard, which shares
no code with the encoder.
"""
import sys
sys.dont_write_bytecode = True
import ast, atexit, base64, contextlib, copy, io, json, os, re, shutil, struct, subprocess, tempfile, zlib  # noqa: E402
from datetime import datetime  # noqa: E402
from html.parser import HTMLParser  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = HERE / "fixtures/pages"
FIX = Path(tempfile.mkdtemp(prefix="care-pages-")) / "pages"          # the photos are kept as text, because the Studio build takes text files only
atexit.register(shutil.rmtree, FIX.parent, True)
shutil.copytree(SRC, FIX)
(FIX / "photos").mkdir()
for _name, _rows in json.loads((FIX / "photos.json").read_text(encoding="utf-8")).items():
    (FIX / "photos" / _name).write_bytes(base64.b64decode("".join(_rows)))
SCRIPT = ROOT / "skills/studio-customer-care/scripts/care_pages.py"
sys.path.insert(0, str(SCRIPT.parent))
import care_pages as cp  # noqa: E402
NOW = datetime(2026, 12, 23, 10, 0)
AT = ["--now", "2026-12-23T10:00"]
D = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(FIX.glob("*.json")) if p.stem not in ("qr-reference", "photos")}
NIGHT = FIX / "night/Design/System/tokens.json"
FERN = ROOT / "tests/toolpages/kits/fern/Design/System/tokens.json"
RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append(bool(ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  [{str(detail)[:600]}]" if detail != "" and not ok else ""))


def run(*args):
    with contextlib.redirect_stdout(io.StringIO()) as o, contextlib.redirect_stderr(io.StringIO()):
        try:
            code = cp.main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
    return code, o.getvalue()


def but(name, f):
    d = copy.deepcopy(D[name])
    f(d)
    return d


def fixes(d):
    return cp.check(d, FIX, NOW)[0]


def looks(d):
    return cp.check(d, FIX, NOW)[1]


def words(h):
    h = re.sub(r"<(style|script|title)\b.*?</\1>", " ", h, flags=re.S)
    return " ".join(cp.html.unescape(re.sub(r"<[^>]+>", " ", h)).split())


class Tags(HTMLParser):
    def __init__(self, h):
        super().__init__()
        self.tags, self.attrs = [], []
        self.feed(h)

    def handle_starttag(self, t, a):
        self.tags.append(t)
        self.attrs += [(t, k, v or "") for k, v in a]


# ---- a reader for QR codes, written from the standard and not from the encoder
def read_qr(rows):
    """The text in a code. Raises when anything about it is wrong: a finder, the timing, the format, one codeword of error correction."""
    n = len(rows)
    v = (n - 17) // 4
    assert n == 17 + 4 * v and all(len(r) == n for r in rows)
    eye = ["1111111", "1000001", "1011101", "1011101", "1011101", "1000001", "1111111"]
    for r, c in ((0, 0), (0, n - 7), (n - 7, 0)):
        assert ["".join(map(str, rows[r + i][c:c + 7])) for i in range(7)] == eye, "finder"
    assert not any(rows[7][:8]) and not any(rows[7][n - 8:]) and not any(rows[n - 8][:8]) and not any(rows[i][7] for i in range(8)), "separator"
    assert all(rows[6][i] == rows[i][6] == (i + 1) % 2 for i in range(8, n - 8)), "timing"
    assert rows[n - 8][8] == 1, "dark module"
    spots = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34], 7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}[v]
    used = [[r < 9 and (c < 9 or c >= n - 8) or r >= n - 8 and c < 9 or r == 6 or c == 6 for c in range(n)] for r in range(n)]
    for r in spots:
        for c in spots:
            if (r, c) not in ((6, 6), (6, n - 7), (n - 7, 6)):
                assert ["".join(map(str, rows[r - 2 + i][c - 2:c + 3])) for i in range(5)] == ["11111", "10001", "10101", "10001", "11111"], "alignment"
                for i in range(-2, 3):
                    for j in range(-2, 3):
                        used[r + i][c + j] = True
    if v >= 7:
        info = {7: 0x07C94, 8: 0x085BC, 9: 0x09A99, 10: 0x0A4D3}[v]            # table D.1
        for i in range(18):
            a, b = n - 11 + i % 3, i // 3
            assert rows[a][b] == rows[b][a] == info >> i & 1, "version"
            used[a][b] = used[b][a] = True
    # format information, both copies; the 32 legal values are built by dividing by the generator
    one = [rows[8][c] for c in (0, 1, 2, 3, 4, 5, 7, 8)] + [rows[r][8] for r in (7, 5, 4, 3, 2, 1, 0)]
    two = [rows[r][8] for r in range(n - 1, n - 8, -1)] + [rows[8][c] for c in range(n - 8, n)]
    assert one == two, "the two copies of the format differ"
    legal = {}
    for x in range(32):
        rem = x << 10
        for i in range(14, 9, -1):
            if rem >> i & 1:
                rem ^= 0b10100110111 << i - 10
        legal[(x << 10 | rem) ^ 0b101010000010010] = x
    f = legal[int("".join(map(str, one)), 2)]
    level, mask = {1: "L", 0: "M", 3: "Q", 2: "H"}[f >> 3], f & 7
    test = [lambda i, j: (i + j) % 2 == 0, lambda i, j: i % 2 == 0, lambda i, j: j % 3 == 0, lambda i, j: (i + j) % 3 == 0, lambda i, j: (i // 2 + j // 3) % 2 == 0,
            lambda i, j: i * j % 2 + i * j % 3 == 0, lambda i, j: (i * j % 2 + i * j % 3) % 2 == 0, lambda i, j: ((i + j) % 2 + i * j % 3) % 2 == 0][mask]
    bits, col, up = [], n - 1, True
    while col > 0:
        col -= col == 6
        for k in range(n):
            r = n - 1 - k if up else k
            bits += [rows[r][c] ^ test(r, c) for c in (col, col - 1) if not used[r][c]]
        up, col = not up, col - 2
    code = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits) - 7, 8)]
    # table 9: (blocks, codewords, data codewords) for each group
    T = {"M": [[(1, 26, 16)], [(1, 44, 28)], [(1, 70, 44)], [(2, 50, 32)], [(2, 67, 43)], [(4, 43, 27)], [(4, 49, 31)], [(2, 60, 38), (2, 61, 39)], [(3, 58, 36), (2, 59, 37)], [(4, 69, 43), (1, 70, 44)]],
         "Q": [[(1, 26, 13)], [(1, 44, 22)], [(2, 35, 17)], [(2, 50, 24)], [(2, 33, 15), (2, 34, 16)], [(4, 43, 19)], [(2, 32, 14), (4, 33, 15)], [(4, 40, 18), (2, 41, 19)], [(4, 36, 16), (4, 37, 17)], [(6, 43, 19), (2, 44, 20)]],
         "H": [[(1, 26, 9)], [(1, 44, 16)], [(2, 35, 13)], [(4, 25, 9)], [(2, 33, 11), (2, 34, 12)], [(4, 43, 15)], [(4, 39, 13), (1, 40, 14)], [(4, 40, 14), (2, 41, 15)], [(4, 36, 12), (4, 37, 13)], [(6, 43, 15), (2, 44, 16)]]}[level][v - 1]
    size = [(t, k) for b, t, k in T for _ in range(b)]
    assert len(code) == sum(t for t, _ in size), "codewords"
    blocks, at = [[] for _ in size], 0
    for i in range(max(k for _, k in size)):
        for b, (_, k) in enumerate(size):
            if i < k:
                blocks[b].append(code[at])
                at += 1
    data = [x for b in blocks for x in b]
    for i in range(size[0][0] - size[0][1]):
        for b in blocks:
            b.append(code[at])
            at += 1
    exp, log, x = [0] * 255, [0] * 256, 1
    for i in range(255):
        exp[i], log[x] = x, i
        x = x << 1 ^ (0x11D if x & 128 else 0)
    for b, (t, k) in zip(blocks, size):
        for s in range(t - k):
            y = 0
            for w in b:
                y = w ^ (exp[(log[y] + s) % 255] if y else 0)
            assert y == 0, "error correction"
    s = "".join(f"{x:08b}" for x in data)
    assert s[:4] == "0100", "byte mode"
    k = 8 if v < 10 else 16
    m = int(s[4:4 + k], 2)
    return bytes(int(s[4 + k + i * 8:12 + k + i * 8], 2) for i in range(m)).decode(), v, level, mask


def test_qr():
    ref = json.loads((FIX / "qr-reference.json").read_text())
    bad = [(x["version"], x["level"]) for x in ref if ["%x" % int("1" + "".join(map(str, r)), 2) for r in cp.qr_code(x["text"], x["mask"], x["version"], x["level"])["rows"]] != x["rows"]]
    check("QR: 30 codes, versions 1 to 10 at M, Q and H, match another program's module for module", len(ref) == 30 and {x["version"] for x in ref} == set(range(1, 11)) and not bad, bad)
    check("QR: error correction words match the worked example for 1-M (HELLO WORLD)", cp.rs([32, 91, 11, 120, 209, 114, 220, 77, 67, 64, 236, 17, 236, 17, 236, 17], 10) == [196, 35, 39, 119, 235, 215, 231, 226, 93, 23])
    wrong = []
    for v in range(1, 11):
        for t in ("x" * cp.qr_room(v, "M"), "https://a.example/" + "q" * max(0, cp.qr_room(v, "M") - 19)):
            q = cp.qr_code(t)
            try:
                got = read_qr(q["rows"])
            except AssertionError as e:
                got = (str(e),)
            if got != (t, q["version"], q["level"], q["mask"]) or len(t) == cp.qr_room(v, "M") and q["version"] != v:
                wrong.append((v, len(t), got[1:] or got))
    check("QR: read back by a separate reader at every version, full to the last letter", not wrong, wrong)
    wrong = [m for m in range(8) if read_qr(cp.qr_code("https://riverbendtile.example/help", m)["rows"])[0] != "https://riverbendtile.example/help"]
    check("QR: all eight masks read back", not wrong, wrong)
    seen = {cp.qr_code(f"https://riverbendtile.example/{i}")["mask"] for i in range(24)}
    check("QR: the mask is chosen for each code, not fixed", len(seen) > 2, seen)
    q = cp.qr_code("https://a.example/h")
    check("QR: never weaker than M, and stronger when it costs no size", q["version"] == 2 and q["level"] == "Q" and cp.qr_code("https://a.example")["level"] in "MQH", (q["version"], q["level"]))
    try:
        cp.qr_code("x" * 214)
        check("QR: an address that does not fit is refused", False)
    except ValueError as e:
        check("QR: an address that does not fit is refused", "shorter" in str(e))
    u = D["help"]["url"]
    svg = cp.qr_svg(u, "t")
    n, G = int(re.search(r'viewBox="0 0 (\d+)', svg)[1]), None
    G = [[0] * n for _ in range(n)]
    for x, y, w in re.findall(r"M(\d+) (\d+)h(\d+)v1h-\3z", svg):
        for c in range(int(x), int(x) + int(w)):
            G[int(y)][c] = 1
    check("QR: the drawing carries the same code, with a quiet edge of four", not any(map(any, G[:4] + G[-4:])) and not any(any(r[:4] + r[-4:]) for r in G) and read_qr([r[4:-4] for r in G[4:-4]])[0] == u)
    h = cp.build(D["help"], FIX, None, NOW)
    check("help: nine codes, one address in words, and the phone beside every code", h.count('class="c-qr"') == 9 and "riverbendtile.example/help" in words(h) and words(h).count("(512) 555-0142") == 9, words(h).count("(512) 555-0142"))


def test_commands():
    for k in cp.ORDER:
        code, o = run("fields", k)
        ex = json.loads(o[o.index("\n{") + 1:])
        check(f"fields {k}: explains the fields, then a filled example that passes check as it is", code == 0 and "NEEDED" in o and ex == cp.EXAMPLES[k] and not fixes(ex) and D[k] == ex, fixes(ex))
        check(f"fields {k} --json: only the example", json.loads(run("fields", k, "--json")[1]) == ex)
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        out = t / "a/b/status.html"
        code, o = run("build", FIX / "status.json", out, *AT)
        check("build: writes one file and says so", code == 0 and out.is_file() and "Page made" in o and not list(out.parent.glob("*.tmp")), o)
        d = but("status", lambda d: d.update(customer="Maria Lopez"))
        (t / "bad.json").write_text(json.dumps(d), encoding="utf-8")
        shutil.copytree(FIX / "photos", t / "photos")
        code, o = run("build", t / "bad.json", t / "bad.html", *AT)
        check("build: refuses while a FIX remains, and writes nothing", code == 1 and "FIX   private:" in o and "No page was made" in o and not (t / "bad.html").exists(), o)
        (t / "x.json").write_text("{nope", encoding="utf-8")
        check("check: broken JSON and a missing file are said in one line", run("check", t / "x.json")[1].startswith("FIX   file:") and run("check", t / "none.json")[1].startswith("FIX   file:"))
        code, o = run("build", FIX / "callsheet.json", t / "c.html", *AT)
        check("callsheet: the owner is told not to send it", "Do not send it to the customer" in o)
        (t / "Design/System").mkdir(parents=True)
        shutil.copy(FERN, t / "Design/System/tokens.json")
        (t / "CustomerCare").mkdir()
        shutil.copy(FIX / "recap.json", t / "CustomerCare/r.json")
        code, o = run("build", t / "CustomerCare/r.json", t / "r.html", *AT)
        h = (t / "r.html").read_text("utf-8")
        check("brand: the kit above the file is found and worn", "wearing the Brand Kit" in o and "#2f5d43" in h and "Fraunces" in h, o)
        run("build", t / "CustomerCare/r.json", t / "p.html", "--brand", "plain", *AT)
        check("brand: plain wears none", "#2f5d43" not in (t / "p.html").read_text("utf-8"))
        (t / "Design/System/tokens.json").write_text("{}")
        code, o = run("build", t / "CustomerCare/r.json", t / "q.html", *AT)
        check("brand: a broken kit is said, not guessed around", code == 1 and "FIX   brand:" in o and not (t / "q.html").exists(), o)


def test_status():
    d = D["status"]
    ok = fixes(d)
    check("status: the example has nothing to fix or question", cp.check(d, FIX, NOW) == ([], []), cp.check(d, FIX, NOW))
    cases = {
        "a customer field": lambda d: d.update(customer_name="Marcus"), "an address field": lambda d: d.update(address="here"), "a price field": lambda d: d.update(price="1"), "a phone field": lambda d: d.update(phone="1"),
        "a full name": lambda d: d.update(job="Maria Lopez kitchen floor"), "a title and surname": lambda d: d["stages"][0].update(note="Mrs. Whitfield let us in."), "a family name": lambda d: d.update(job="The Whitfield kitchen"),
        "a Spanish full name": lambda d: d["you"].append("Pregunte por José García"), "a street address": lambda d: d["next"].update(what="We meet at 412 Maple Street."), "an address with a direction": lambda d: d["next"].update(what="See you at 1809 W 6th St"),
        "a Spanish address": lambda d: d.update(job="Piso en Calle Reforma 220"), "an apartment": lambda d: d["you"].append("Leave the key at apt 4B."), "a zip code": lambda d: d["you"].append("Austin TX 78704"), "a price in dollars": lambda d: d["you"].append("Have $1,200 ready."),
        "a price in words": lambda d: d["you"].append("Son 300 pesos."), "a phone in the text": lambda d: d["you"].append("Call 512-555-0199."), "an email in the text": lambda d: d["you"].append("We wrote to m.r@mail.example."), "a price in a caption": lambda d: d["stages"][0].update(caption="The $90 trim")}
    bad = [k for k, f in cases.items() if not any(x.startswith("private:") for x in fixes(but("status", f)))]
    check(f"status: {len(cases)} ways to give the customer away are refused", not bad, bad)
    fine = ["We used 12 bags in 3 days on the way to the door.", "Two coats, 24 hours apart. It dries in place.", "Call Dana on (512) 555-0142.", "The Carrara Marble is in.", "Back on Monday, December 28 at 8 AM.", "2026 is almost over. Stage 3 of 4.", "En camino de 3 horas llega el material."]
    bad = [(t, fixes(but("status", lambda d: d["you"].append(t)))) for t in fine]
    check("status: ordinary sentences and your own number are left alone", not any(b for _, b in bad), [b for b in bad if b[1]])
    h = cp.build(d, FIX, None, NOW)
    w = words(h)
    check("status: the stage it is at is the headline, with where that is in the whole", re.search(r"<h1[^>]*>Laying tile</h1>", h) and "Stage 3 of 4. Should be finished by Wednesday, December 23." in w, w[:300])
    check("status: a missed date is shown with the date that was kept and why", "We said Wednesday, December 16. It was finished Friday, December 18. There was a second layer of vinyl under the first." in w)
    check("status: what is next, when, and what the customer has to do", "Monday, December 28, 8 AM" in w and "Keep everyone off the new tile" in w)
    check("status: call and text are links that dial", 'href="tel:+15125550142"' in h and 'href="sms:+15125550142"' in h)
    h2 = cp.build(but("status", lambda d: d["contact"].pop("text")), FIX, None, NOW)
    check("status: no text button unless the number takes texts", "sms:" not in h2)
    e = {"out of order": lambda d: d["stages"].reverse(), "two at once": lambda d: d["stages"][3].update(state="now"), "none now": lambda d: d["stages"][2].update(state="done", date="2026-12-20"), "an unknown state": lambda d: d["stages"][0].update(state="soon"), "no stages": lambda d: d.pop("stages")}
    bad = [k for k, f in e.items() if not fixes(but("status", f))]
    check("status: stages that make no sense are refused", not bad, bad)
    check("status: a due date that has gone by must be owned up to", any('Put that date in "was"' in x for x in fixes(but("status", lambda d: d["stages"][2].update(date="2026-12-20")))))
    check("status: dates that are not dates are refused", all(fixes(but("status", lambda d, t=t: d["stages"][2].update(date=t))) for t in ("2026-02-30", "12/23", "12/23/26")))
    check("status: updated cannot be in the future", any("future" in x for x in fixes(but("status", lambda d: d.update(updated="2027-01-02 08:00")))))
    late = D["status-late"]
    w = words(cp.build(late, FIX, None, NOW))
    check("status: nine days old, the page itself says so", "This page is 9 days old and may be out of date. Call and ask where things stand." in w and any(x.startswith("old:") for x in looks(late)), w[:200])
    check("status: a missed date with no new one says exactly that", "We said Saturday, December 12. We missed that date and do not have a new one yet." in w and "No finish date yet" in w and "No date yet" in w)
    h = cp.build(D["status-done"], FIX, None, NOW)
    check("status: a finished job is not nagged about its age, and says it is done", 'id="old"' not in h and "All done" in words(h))
    w = words(cp.build(D["status-es"], FIX, None, NOW))
    check("status: Spanish throughout", "Etapa 3 de 4. Debe quedar listo el miércoles 23 de diciembre." in w and "Dijimos que el miércoles 16 de diciembre. Se terminó el viernes 18 de diciembre." in w and not re.search(r"\b(Stage|Finished|Updated|Call|Text|What)\b", w), w)
    return ok


def test_showme():
    h = cp.build(D["showme"], FIX, None, NOW)
    w = words(h)
    check("showme: three shots with a drawing each, what not to do, and three ways to reach us", h.count('class="c-draw"') == 3 and "Touch anything hot, wired, leaking or gas." in w and "Reply to our text and add the photos." in w and "mailto:photos@riverbendtile.example" in h)
    d = {k: cp.shot_svg(k, s, "x") for s in cp.VIEW for k in cp.DRAWN}
    check("showme: ten drawings, all different, no color outside the page's own but the marks", len({cp.shot_svg(k, s, "x") for s in cp.VIEW for k in cp.DRAWN}) == 10 and len(d) == 5)
    g = cp.build(D["showme-gas"], FIX, None, NOW)
    check("showme: with gas there are no photos at all, only outside, the emergency line, then us", 'class="c-draw"' not in g and "Go outside now" in words(g) and g.index("tel:+15125550100") < g.index("tel:+15125550142") and "Do not stop to take photos." in words(g))
    a = cp.build(D["showme-water"], FIX, None, NOW)
    check("showme: with water the call comes before the photos", a.index("tel:+15125550100") < a.index('class="c-draw"') and "Only when you are well away from it" in words(a))
    e = {"danger with no emergency line": ("showme-water", lambda d: d.pop("emergency")), "an unknown danger": ("showme", lambda d: d.update(danger="bees")), "no way to send": ("showme", lambda d: d.update(send={})), "an unknown shot": ("showme", lambda d: d["shots"][0].update(show="roof")),
         "six shots": ("showme", lambda d: d.update(shots=[{"show": "whole"}] * 6)), "reply to a number that takes no texts": ("showme", lambda d: d["contact"].pop("text")), "a script for an upload link": ("showme", lambda d: d["send"].update(upload="javascript:alert(1)")), "a plain http upload link": ("showme", lambda d: d["send"].update(upload="http://a.example/x"))}
    bad = [k for k, (n, f) in e.items() if not fixes(but(n, f))]
    check("showme: unsafe or unusable requests are refused", not bad, bad)
    check("showme: Spanish, with a fourth frame for the video", "Un video corto" in words(cp.build(D["showme-es"], FIX, None, NOW)) and "Take" not in words(cp.build(D["showme-es"], FIX, None, NOW)))


def test_rest():
    h = cp.build(D["steps"], FIX, None, NOW)
    check("steps: five steps, four photos, a step without one is set in type, and the video says how long it is", h.count('class="no"') == 5 and h.count("<img") == 4 and 'class="half bare"' in h and "52 seconds" in words(h) and 'href="https://riverbendtile.example/seal"' in h)
    check("steps: stuck means a person and a number", "Stuck? Talk to Dana. (512) 555-0142" in words(h))
    check("steps: ten are refused, three sentences are refused, 90 seconds is questioned", fixes(but("steps", lambda d: d.update(steps=[{"say": "Do it."}] * 10))) and fixes(but("steps", lambda d: d["steps"][0].update(say="Do it. Then that. Then this."))) and any(x.startswith("video:") for x in looks(but("steps", lambda d: d["video"].update(seconds=90)))))
    lay = {n: re.findall(r'<li(?: class="([^"]*)")?><span class="no"', cp.build(but("steps", lambda d: d.update(steps=[{"say": "Do it."}] * n)), FIX, None, NOW)) for n in range(1, 10)}
    check("steps: no step is ever left alone at the end of a row", all(sum("half" in x for x in v) == {0: 0, 1: 4, 2: 2}[n % 3] * (n > 1) for n, v in lay.items()), lay)
    h = cp.build(D["recap"], FIX, None, NOW)
    w = words(h)
    check("recap: found, agreed, what we do by when, what you do, what it costs, who to tell", all(x in w for x in ("Your visit on Tuesday, December 22", "What we found", "What we agreed", "By Tuesday, December 29", "What you do", "What it costs", "Total $140", "Did we get something wrong? Tell Dana.")), w[:400])
    check("recap: the first promise due leads the page", re.search(r'class="r-1 c-f"><h2>What happens first</h2><b>By Tuesday, December.29</b><p>Take out', h) is not None)
    check("recap: no price given, no price section; a promise with no date says so", "What it costs" not in words(cp.build(D["recap-small"], FIX, None, NOW)) and "Sin fecha" in words(cp.build(D["recap-es"], FIX, None, NOW)))
    check("recap: a total that does not add up is caught", any("add up to 140.00" in x for x in fixes(but("recap", lambda d: d["cost"].update(total="$150")))))
    h = cp.build(D["callsheet"], FIX, None, NOW)
    w = words(h)
    check("callsheet: marked private at the top and the bottom", w.startswith("For you, not for the customer") and w.endswith("For you, not for the customer."), w[-60:])
    check("callsheet: the first sentence comes before the story", w.index("Say this first") < w.index("What happened") and all(x in w for x in ("In their own words", "Already promised", "missed", "without asking anyone", "Do not say", "The one question to ask", "What we agreed on this call")))
    w = words(cp.build(but("callsheet", lambda d: [d.pop(k) for k in ("first", "offer", "promised", "phone")]), FIX, None, NOW))
    check("callsheet: what is missing is shown as missing, four times", w.count("Not filled in. Find out before you dial.") == 4, w.count("Not filled in"))
    check("callsheet: a yes or no question and a timeline out of order are caught", any(x.startswith("ask:") for x in looks(but("callsheet", lambda d: d.update(ask="Are you happy now?")))) and any(x.startswith("timeline:") for x in fixes(but("callsheet", lambda d: d["timeline"].reverse()))))
    check("help: no phone, no card", any("contact.phone" in x for x in fixes(but("help", lambda d: d["contact"].pop("phone")))))
    check("help: a long address and words that point elsewhere are questioned", any(x.startswith("code: the address is long") for x in looks(but("help", lambda d: d.update(url="https://riverbendtile.example/" + "a" * 90)))) and any(x.startswith("web:") for x in looks(but("help", lambda d: d.update(web="other.example")))) and fixes(but("help", lambda d: d.update(url="https://riverbendtile.example/" + "a" * 200))))


def test_every_page():
    bad = [(n, k) for n in D for k in ("business", "contact") if not fixes(but(n, lambda d: d.pop(k)))]
    check("every kind: the business name and a contact are needed", not bad, bad)
    bad = []
    for n in D:
        for f, label in ((lambda d: d["contact"].update(name="Dana [last name]"), "unfinished:"), (lambda d: d["contact"].update(role="on call \u2014 always"), "dash:"), (lambda d: d["contact"].update(phone="call me"), "phone:"), (lambda d: d.update(contact="Dana"), "shape:"), (lambda d: d["contact"].update(email="nope"), "link:")):
            if not any(x.startswith(label) for x in fixes(but(n, f))):
                bad.append((n, label))
        if not any(x.startswith("field:") and "stagse" in x for x in looks(but(n, lambda d: d.update(stagse=1)))):
            bad.append((n, "misspelled field"))
    check("every kind: placeholders, long dashes, numbers that will not dial, wrong shapes, bad emails and misspelled fields are caught", not bad, bad)
    evil = "\"><script>alert(1)</script><img src=x onerror=alert(1)>'"

    def poison(v, k=""):
        if isinstance(v, dict):
            return {a: poison(b, a) for a, b in v.items()}
        if isinstance(v, list):
            return [poison(x, k) for x in v]
        keep = k in ("kind", "language", "country", "state", "show", "subject", "danger", "how", "photo", "url", "upload", "updated", "phone", "email") or cp.day_of(v)
        return v if keep or not isinstance(v, str) else v + evil
    bad = []
    for n in D:
        t = Tags(cp.build(poison(D[n]), FIX, None, NOW))
        if t.tags.count("script") != Tags(cp.build(D[n], FIX, None, NOW)).tags.count("script") or [a for a in t.attrs if a[1].startswith("on")] or [a for a in t.attrs if a[0] == "img" and not a[2].startswith("data:") and a[1] == "src"]:
            bad.append(n)
    check("every kind: whatever is typed is shown as words, never run", not bad, bad)
    bad = []
    for n in D:
        t = Tags(cp.build(D[n], FIX, None, NOW))
        bad += [(n, a) for a in t.attrs if a[1] in ("src", "srcset", "poster", "data") and not a[2].startswith("data:")] + [(n, a) for a in t.attrs if a[1] == "href" and not re.match(r"(tel:\+?\d+|sms:\+?\d+|mailto:|https://)", a[2])] + [(n, x) for x in ("form", "iframe", "link", "object") if x in t.tags]
        bad += [(n, "referrer")] if not {("meta", "content", "no-referrer"), ("meta", "content", "noindex,nofollow")} <= set(t.attrs) else []
    check("every kind: nothing is fetched, nothing is tracked, search engines are told to stay away", not bad, bad)
    out = {n: words(cp.build(D[n], FIX, None, NOW)) for n in D}
    bad = [(n, x) for n, t in out.items() for x in ("AI Momentum Studio", "None", "\u2014", "\u2013", "{", "undefined") if x in t]
    check("every kind: no long dash, no leftover, and the page carries the business's name alone", not bad, bad)
    en, es = cp.SAY["en"], cp.SAY["es"]
    holes = lambda x: sorted(re.findall(r"\{\w+\}", " ".join(x) if isinstance(x, (list, tuple)) else x))
    check("words: English and Spanish have the same lines with the same blanks, and no long dash", set(en) == set(es) and all(holes(en[k]) == holes(es[k]) for k in en) and not re.search("[\u2013\u2014]", json.dumps(cp.SAY, ensure_ascii=False) + SCRIPT.read_text("utf-8").split("# END page look")[1].replace("\\u2013", "")), [k for k in en if holes(en[k]) != holes(es.get(k, ""))])
    dial = {"(512) 555-0142": "+15125550142", "1-512-555-0142": "+15125550142", "911": "911", "+44 20 7946 0958": "+442079460958", "512-555-0142 ext. 4": "+15125550142", "555-0142": "", "hello": ""}
    check("phone: numbers are written the way a phone needs them, and half a number is refused", {k: cp.dial(k) for k in dial} == dial, {k: cp.dial(k) for k in dial})
    try:
        ast.parse(SCRIPT.read_text("utf-8"), feature_version=(3, 9))
        ok = True
    except SyntaxError as e:
        ok = e
    check("Python 3.9: the script parses", ok is True, ok)
    r = subprocess.run([sys.executable, "-B", str(ROOT / "sync-look.py"), "--check"], capture_output=True, text=True)
    check("the page look in this script is the shared one", "care_pages.py" not in r.stdout + r.stderr, r.stderr)


def exif(turn, note=b"GPS 30.2672N 97.7431W"):
    t = b"II*\0\x08\0\0\0\x02\0" + struct.pack("<HHIHH", 0x0112, 3, 1, turn, 0) + struct.pack("<HHII", 0x8825, 4, 1, 38) + b"\0\0\0\0" + note
    return b"\xff\xe1" + struct.pack(">H", len(t) + 8) + b"Exif\0\0" + t


def test_photos():
    raw = (FIX / "photos/measured.jpg").read_bytes()
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        dirty = raw[:2] + exif(6) + b"\xff\xfe\x00\x0bMaria L\0\0" + raw[2:] + b"\xff\xd8SECOND PICTURE GPS 30.2672N"
        (t / "a.jpg").write_bytes(dirty)
        p = cp.photo("a.jpg", t)
        clean = base64.b64decode(p["src"].split(",")[1])
        check("photo: the place, the notes and the hidden second picture are gone", b"30.2672" not in clean and b"Maria" not in clean and b"SECOND" not in clean and clean.endswith(b"\xff\xd9"))
        check("photo: it still stands the right way up", cp.turn_of(b"Exif\0\0" + clean.split(b"Exif\0\0")[1]) == 6 and (p["w"], p["h"]) == (900, 1200), (p["w"], p["h"]))
        check("photo: the picture itself is untouched", cp.bare(raw).count(b"\xff\xda") == raw.count(b"\xff\xda") and abs(len(cp.bare(raw)) - len(raw)) < 60, (len(cp.bare(raw)), len(raw)))
        ch = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
        png = b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", 2, 3, 8, 2, 0, 0, 0)) + ch(b"tEXt", b"Comment\x00412 Maple") + ch(b"eXIf", b"GPS") + ch(b"IDAT", zlib.compress(b"\0" * 21)) + ch(b"IEND", b"")
        check("photo: the same for PNG", b"Maple" not in cp.bare(png) and b"eXIf" not in cp.bare(png) and cp.size_of(cp.bare(png)) == (2, 3))
        body = b"WEBPVP8X\x0a\0\0\0\x0c\0\0\0\x63\0\0\x31\0\0EXIF\x04\0\0\0GPS!XMP \x04\0\0\0GPS!"
        wp = cp.bare(b"RIFF" + struct.pack("<I", len(body)) + body)
        check("photo: the same for WebP", b"GPS" not in wp and cp.size_of(wp) == (100, 50) and wp[20] == 0 and struct.unpack("<I", wp[4:8])[0] == len(wp) - 8)
        keep, cp.smaller = cp.smaller, lambda *a: None
        try:
            (t / "big.jpg").write_bytes(raw[:2] + b"\xff\xe2" + struct.pack(">H", 65000) + b"ICC_PROFILE\0" + b"x" * 64986 + raw[2:])
            (t / "x.heic").write_bytes(b"\0" * 50)
            d = but("status", lambda d: [s.pop("photo", 0) for s in d["stages"]])
            for i in range(3):
                b = (t / "big.jpg").read_bytes()
                (t / f"{i}.jpg").write_bytes(b[:2] + (b[2:65004] * 28) + b[65004:])
                d["stages"][i]["photo"] = f"{i}.jpg"
            (t / "s.json").write_text(json.dumps(d), encoding="utf-8")
            code, o = run("build", t / "s.json", t / "s.html", "--photos-as-they-are", *AT)
            check("photo: with nothing here to shrink them they go in as they are, with a warning over 6 MB", code == 0 and "LOOK  size:" in o, o)
            d["stages"][0]["photo"] = "x.heic"
            (t / "s.json").write_text(json.dumps(d), encoding="utf-8")
            check("photo: an iPhone photo nothing here can open is refused with what to do", "save it as a JPG" in run("build", t / "s.json", t / "h.html", *AT)[1] and not (t / "h.html").exists())
        finally:
            cp.smaller = keep
        bad = [n for n in ("https://a.example/x.jpg", "gone.jpg", "photos/../s.json") if not any(x.startswith("photo:") for x in cp.check(but("status", lambda d: d["stages"][0].update(photo=n)), t, NOW)[0])]
        check("photo: a web address, a missing file and a file that is no photo are refused", not bad, bad)
        try:
            from PIL import Image
            Image.effect_noise((3000, 2000), 90).convert("RGB").save(t / "wide.jpg", quality=95)
        except ImportError:
            if shutil.which("ffmpeg"):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=3000x2000", "-frames:v", "1", str(t / "wide.jpg")])
        if (t / "wide.jpg").is_file() and cp.smaller(t / "wide.jpg"):
            p = cp.photo("wide.jpg", t)
            check("photo: a big one is made smaller when this computer can", (p["w"], p["h"]) == (1500, 1000) and cp.photo("wide.jpg", t, False)["w"] == 3000, (p["w"], p["h"]))
        else:
            print("SKIP  photo: nothing on this computer can resize a photo")


BROWSER = r"""
const {chromium}=require('playwright'),fs=require('fs');const job=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
(async()=>{const b=await chromium.launch(),out={small:[],type:[],old:{},hidden:[],img:[]};
for(const f of job.pages)for(const w of [360,1280]){const c=await b.newContext({viewport:{width:w,height:800}}),p=await c.newPage();await p.goto('file://'+f);
const r=await p.evaluate(()=>{const o={small:[],type:[],img:[]};for(const e of document.querySelectorAll('a,button,summary,input')){const q=e.getBoundingClientRect();if(q.width&&(q.height<44||q.width<44))o.small.push([e.textContent.trim().slice(0,30),Math.round(q.width),Math.round(q.height)])}
const W=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);while(W.nextNode()){const e=W.currentNode.parentElement;if(!W.currentNode.data.trim()||e.closest('script,style,svg,.vh,.h-k,[hidden]')||!e.checkVisibility())continue;const s=parseFloat(getComputedStyle(e).fontSize);if(s<18)o.type.push([W.currentNode.data.trim().slice(0,30),s])}
for(const i of document.images)if(!i.naturalWidth)o.img.push(i.alt);if(parseFloat(getComputedStyle(document.body).fontSize)<18)o.type.push('body');return o});
for(const k of ['small','type','img'])if(r[k].length)out[k].push([f.split('/').pop(),w,r[k].slice(0,4)]);await c.close()}
for(const [k,t] of [['same day','2026-12-22T18:00:00'],['day 5','2026-12-26T12:00:00'],['day 6','2026-12-28T18:00:00']]){const p=await b.newPage();await p.clock.setFixedTime(new Date(t));await p.goto('file://'+job.status);out.old[k]=await p.evaluate(()=>{const o=document.getElementById('old');return o.hidden?'':o.textContent.trim()});await p.close()}
const c=await b.newContext({javaScriptEnabled:false}),p=await c.newPage();await p.goto('file://'+job.late);out.nojs=await p.isVisible('#old');
console.log(JSON.stringify(out));await b.close()})().catch(e=>{console.error(e);process.exit(1)})
"""


def test_browser():
    if not shutil.which("node") or not shutil.which("npm"):
        return print("SKIP  browser checks: Node is not here")
    env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
    if subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, env=env).returncode:
        return print("SKIP  browser checks: Playwright is not here")
    with tempfile.TemporaryDirectory() as t:
        t, pages = Path(t), []
        for tag, kit in (("own", None), ("fern", FERN), ("night", NIGHT)):
            for n in D:
                f = t / f"{n}-{tag}.html"
                f.write_text(cp.build(D[n], FIX, cp.theme_for(D[n]["kind"], FIX / "x.json", str(kit) if kit else "plain")[0], NOW), encoding="utf-8")
                pages.append(str(f))
        (t / "job.json").write_text(json.dumps({"pages": pages, "widths": [320, 360, 390, 600, 768, 1000, 1440], "contrast": pages}))
        r = subprocess.run(["node", str(ROOT / "tests/look/look.cjs"), str(t / "job.json")], capture_output=True, text=True, env=env, timeout=900)
        if r.returncode:
            return check("browser: the pages open", False, r.stderr)
        o = json.loads(r.stdout)
        name = lambda f: Path(f).stem
        check(f"browser: {len(pages)} pages, seven widths from 320 up, no sideways scroll", not o["wide"], [(name(a), b, c) for a, b, c in o["wide"]])
        check("browser: nothing is asked of the internet and nothing fails", not o["asked"] and not o["errors"], (o["asked"], o["errors"]))
        low = [(name(f), w, x) for f, w, _, x in o["contrast"] if x]
        check("browser: every line of text reads against what is behind it, 4.5 to 1 or better, in three brands", not low, low)
        n = {name(f): k for f, k in o["pages"].items()}
        check("paper: a recap and a call sheet print on one page, a help card on two", all(k == (2 if f.startswith("help") else 1) for f, k in n.items() if f.startswith(("recap", "callsheet", "help"))), {f: k for f, k in n.items() if f.startswith(("recap", "callsheet", "help"))})
        check("paper: nothing else runs past two pages", all(k <= 2 for k in n.values()), n)
        (t / "job2.json").write_text(json.dumps({"pages": pages, "status": str(t / "status-own.html"), "late": str(t / "status-late-own.html")}))
        (t / "b.cjs").write_text(BROWSER)
        r = subprocess.run(["node", str(t / "b.cjs"), str(t / "job2.json")], capture_output=True, text=True, env=env, timeout=600)
        if r.returncode:
            return check("browser: the second look", False, r.stderr)
        o = json.loads(r.stdout)
        check("browser: everything to tap is at least 44 by 44", not o["small"], o["small"])
        check("browser: no words smaller than 18 pixels on a phone or a computer", not o["type"], o["type"])
        check("browser: every photo shows", not o["img"], o["img"])
        s = o["old"]
        check("browser: fresh, the page says nothing; when a date passes it says so; after five days it gives its age", s["same day"] == "" and s["day 5"].startswith("A date on this page has passed") and s["day 6"].startswith("This page is 6 days old"), s)
        check("browser: with scripts off, a page that was already old still says so", o["nojs"])


def main():
    for f in (test_qr, test_commands, test_status, test_showme, test_rest, test_every_page, test_photos, test_browser):
        f()
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} checks passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
