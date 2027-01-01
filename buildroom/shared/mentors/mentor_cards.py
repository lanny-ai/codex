#!/usr/bin/env python3
"""Mentor tools card checker: reads the lesson cards and the steps that cite them.

A lesson card is a paraphrase of one idea a mentor teaches, with where it came from and how sure we are. The format is in
shared/mentors/card-format.md. A step cites its cards on a line that starts "Cards:" with the ids in backticks.

Commands:
  python3 mentor_cards.py check [PATH ...] [--windows FILE]
        PATH is a tool's folder, a folder of card files or one card file. With no PATH it reads the tool this script sits in.
        --windows is the file of hashed word runs from the research notes; a card that repeats one is refused.
  python3 mentor_cards.py list [PATH ...]      one line for each card
  python3 mentor_cards.py show ID [PATH ...]   one card, whole
  python3 mentor_cards.py version

Output: FIX lines (must change), then LOOK lines (read again), then the totals, then exactly one NEXT line. Exit 0 when
nothing is left to fix, 1 when something must be fixed, 2 when the command itself is wrong.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import hashlib, json, re  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mentor_text as mt  # noqa: E402

VERSION = mt.VERSION
HEAD = re.compile(r"^## Card: ([a-z0-9-]+) \(v(\d+)\)\s*$")
FIELDS = ("Title", "Mentor", "Source", "Kind", "Quality", "Quality note", "Teaching", "Left out", "Boundary")
FIELD = re.compile(r"^(" + "|".join(FIELDS) + r"):\s*(.*)$")
CITE = re.compile(r"^\s*(?:[-*]\s+)?Cards:(.*)$")
KINDS = ["{}, not a quotation".format(k) for k in ("worksheet paraphrase", "scripted audio paraphrase", "talk transcript paraphrase",
                                                   "course transcript paraphrase", "book paraphrase")]
QUALITIES = ("solid", "transcript-only", "needs check against a licensed edition")
FIRST_PERSON = re.compile(r"\b(?:I|I'm|I've|I'll)\b|\b(?i:my|me|mine|myself)\b")
WINDOW = 13  # a run of more than twelve words


def words(text):
    return re.findall(r"[a-z0-9']+", str(text).lower().replace("\u2019", "'"))


def windows(text):
    """The hash of every run of thirteen words in the text. The research fixture is built with this same function."""
    w = words(text)
    return {hashlib.sha256(" ".join(w[i:i + WINDOW]).encode("utf-8")).hexdigest() for i in range(len(w) - WINDOW + 1)}


def read(paths):
    """(cards, cites) found in the markdown files under the paths. A card is a dict; a cite is (file, line number, id)."""
    files = []
    for p in map(Path, paths):
        files += sorted(p.rglob("*.md")) if p.is_dir() else [p]
    cards, cites = [], []
    for f in files:
        card, field = None, None
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            h = HEAD.match(line)
            if h:
                card = {"id": h.group(1), "version": int(h.group(2)), "file": f.name, "line": n, "raw": [line]}
                cards.append(card)
                field = None
                continue
            if line.startswith("#") or line.startswith("<!--") or line.startswith("```"):
                card = None
            c = CITE.match(line)
            if c and not card:
                cites += [(f.name, n, i) for i in re.findall(r"`([a-z0-9-]+)`", c.group(1))]
            if card:
                card["raw"].append(line)
                m = FIELD.match(line)
                if m:
                    field = m.group(1)
                    card[field] = m.group(2).strip()
                elif field and line.strip():
                    card[field] += " " + line.strip()
    for c in cards:
        c["text"] = "\n".join(c.pop("raw")).strip()
    return cards, cites


def card_problems(c, hashes):
    """The FIX lines for one card."""
    fix, where = [], "{} in {}".format(c["id"], c["file"])

    def add(label, text):
        fix.append((label, text, where))
    mentor, source = c.get("Mentor", ""), c.get("Source", "")
    if not source or not mentor or mentor not in source or not any(p.strip() for p in source.replace(mentor, "", 1).split(",")):
        add("source", "Add a Source line that names the mentor and the program or book, for example: Mentor name, program, part.")
    if c.get("Kind") not in KINDS:
        add("kind", "Kind must be one of: " + "; ".join(KINDS) + ".")
    if c.get("Quality") not in QUALITIES or not c.get("Quality note"):
        add("quality", "Quality must be exactly one of: " + "; ".join(QUALITIES) + ". Quality note says why.")
    if not c.get("Boundary"):
        add("boundary", "Add a Boundary line: what is the mentor's teaching and what is this tool's own structure.")
    n = len(c.get("Teaching", "").split())
    if n < 40 or n > 200:
        add("teaching", "Teaching has {} words. Write the paraphrase in 40 to 200 of our own words.".format(n))
    if any(len((a or b).split()) > 12 for a, b in mt.QUOTED.findall(c["text"])) or windows(c["text"]) & hashes:
        add("quote", "A run of more than twelve words is quoted or copied from a source. Paraphrase it.")
    ours = [("card", "\n".join(c.get(k, "") for k in ("Title", "Quality note", "Teaching", "Boundary")))]
    fix += [(label, text, where) for label, text, _ in mt.wording(ours, "card")[0] if label in ("claim", "promise")]
    if mt.DASH.search(c["text"]):
        add("dash", "Take out the dash; use a comma, a period or 'and'.")
    if mt.PRIVATE.search(c["text"]) or mt.PHONE.search(c["text"]):
        add("private", "Take out the private path, file name, email address or phone number. Credit the program by its public name.")
    if FIRST_PERSON.search(mt.QUOTED.sub("", c.get("Teaching", ""))):
        add("voice", "The card speaks in the first person. Write about what the mentor teaches, never as the mentor.")
    return fix


def check(paths, hashes=frozenset()):
    """(fixes, looks, cards) for everything under the paths."""
    cards, cites = read(paths)
    fix, look, first = [], [], {}
    for c in cards:
        fix += card_problems(c, hashes)
        if first.setdefault(c["id"], c)["text"] != c["text"]:
            fix.append(("copy", "This card has different text in {}. Every copy is written from shared/mentors/cards.".format(first[c["id"]]["file"]),
                        "{} in {}".format(c["id"], c["file"])))
        if mt.STUDIO.search(c["text"]):
            look.append(("studio", "A word here is blocked or reworded by the second brand build. Say you, the first seven days, or from today to December 31.",
                         "{} in {}".format(c["id"], c["file"])))
    for f, n, i in cites:
        if i not in first:
            fix.append(("missing", "This step cites the card {}, and no card file here holds it.".format(i), "{} line {}".format(f, n)))
    cited = {i for _, _, i in cites}
    if cites:
        look += [("unused", "No step cites this card.", "{} in {}".format(i, c["file"])) for i, c in first.items() if i not in cited]
    return fix, look, cards


def usage(msg):
    print(msg)
    print("NEXT: " + mt.tell("Run: python3 mentor_cards.py check [PATH ...] (or: list, show ID, version)"))
    return 2


def main(argv):
    cmd, rest = (argv[0] if argv else ""), argv[1:]
    if cmd == "version":
        print(VERSION)
        print("NEXT: Compare this with the version in SKILL.md; when they differ, set up this tool on this computer again.")
        return 0
    if cmd not in ("check", "list", "show"):
        return usage(__doc__.strip().split("\n\n")[0])
    hashes = frozenset()
    if "--windows" in rest:
        i = rest.index("--windows")
        if i + 1 >= len(rest) or not Path(rest[i + 1]).is_file():
            return usage("--windows needs the file of hashed word runs.")
        hashes = frozenset(json.loads(Path(rest[i + 1]).read_text(encoding="utf-8"))["hashes"])
        rest = rest[:i] + rest[i + 2:]
    want = rest.pop(0) if cmd == "show" and rest else None
    if cmd == "show" and not want:
        return usage("show needs a card id.")
    paths = rest or [HERE / "cards" if (HERE / "cards").is_dir() else HERE.parent]
    gone = [str(p) for p in paths if not Path(p).exists()]
    if gone:
        return usage("Nothing at {}.".format(", ".join(gone)))
    fix, look, cards = check(paths, hashes)
    if cmd == "list":
        seen = set()
        for c in cards:
            if c["id"] not in seen:
                seen.add(c["id"])
                print("{} (v{}): {} [{}]".format(c["id"], c["version"], c.get("Title", ""), c.get("Quality", "")))
        print("NEXT: Read a card with: show ID")
        return 0
    if cmd == "show":
        hit = [c for c in cards if c["id"] == want]
        if not hit:
            return usage("No card named {} here.".format(want))
        print(hit[0]["text"])
        print("\nNEXT: Teach this in two to four plain sentences, name the mentor and the source, then ask one question.")
        return 0
    print("{} card(s) read.".format(len({c["id"] for c in cards})))
    return mt.report(fix, look, "Fix each FIX line in shared/mentors/cards or the step that cites the card, then check again." if fix else
                     "The cards are clear. Teach from them in plain words and name the source.")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
