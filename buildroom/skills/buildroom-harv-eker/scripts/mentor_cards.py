#!/usr/bin/env python3
"""Mentor tools card checker: reads the lesson cards and the steps that cite them.

A lesson card is a paraphrase of one idea a mentor teaches, with where it came from and how sure we are. The format is in
shared/mentors/card-format.md. A step cites its cards on a line that starts "Cards:" with the ids in backticks, or in the
Cards column of a question table. A Cards line written another way (small letters, bold, in a quote block, "Card:", "Lesson
cards:", ids with no backticks) is still read, so a card it names and the tool does not hold is still found. Every question
heading needs a Cards line of its own; a step that teaches from no card says "Cards: none".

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
NEAR_HEAD = re.compile(r"^\s*#{1,6}\s*Card\b|^[\s>*_-]*Card\s*:?\s*[\w-]+\s*\(v\d+\)", re.I)  # a line that is meant as a card heading
CITE = re.compile(r"^[\s>]*(?:[-*]\s+)?\**(?:lesson\s+)?(?:cards?|tarjetas?)\**\s*(?::|\s-)\**(.*)$", re.I)
CELLS = lambda line: [c.strip() for c in line.strip().strip("|").split("|")]  # noqa: E731
CITED = re.compile(r"`([^`]+)`|\b([A-Za-z0-9]+(?:-[A-Za-z0-9]+)+)\b")
QUESTION = re.compile(r"^#{2,4}\s+(?:Question|Pregunta)\s+\d", re.I)
AS_SPOKEN = re.compile(r"\bin\s+(?:her|his|their|\w+['\u2019]s)\s+(?:own\s+)?words\b|\b(?:she|he)\s+(?:says|said|writes|wrote)\s*[:,]\s*(?:quote\b)?|"
                       r"\bas\s+(?:she|he|\w+)\s+(?:puts|put)\s+it\b|\b(?:exact|own)\s+wording\b|\bend\s+quote\b|\bword\s+for\s+word\b", re.I)
# Other ways to mark borrowed words: backticks, low and high German marks, corner brackets.
MARKED = re.compile("`([^`]+)`|[\u201e\u201a]([^\u201c\u2018\u201d]+)[\u201c\u2018\u201d]|[\u300c\u300e]([^\u300d\u300f]+)[\u300d\u300f]")
GENERIC_PROGRAM = re.compile(r"^(?:an?|some|various|several|many|the\s+usual|assorted)\b", re.I)
FAULTS = {"heading": ("heading", "This reads like a card heading and is not in the form '## Card: id (v1)', so the card under it is not read."),
          "cite": ("cite", "This Cards line names no card. Give each id in backticks."),
          "uncited": ("cite", "This question has no Cards line. Each question names the cards it teaches from, on a line that starts 'Cards:'.")}
KINDS = ["{}, not a quotation".format(k) for k in ("worksheet paraphrase", "scripted audio paraphrase", "talk transcript paraphrase",
                                                   "course transcript paraphrase", "book paraphrase")]
QUALITIES = ("solid", "transcript-only", "first-edition wording")
FIRST_PERSON = re.compile(r"\b(?:I|I'm|I've|I'll)\b|\b(?i:my|me|mine|myself)\b")
WINDOW = 13  # a run of more than twelve words


def words(text):
    return re.findall(r"[a-z0-9']+", str(text).lower().replace("\u2019", "'"))


def windows(text):
    """The hash of every run of thirteen words in the text. The research fixture is built with this same function."""
    w = words(text)
    return {hashlib.sha256(" ".join(w[i:i + WINDOW]).encode("utf-8")).hexdigest() for i in range(len(w) - WINDOW + 1)}


def read(paths):
    """(cards, cites, faults) found in the markdown files under the paths. A card is a dict; a cite is (file, line number, id);
    a fault is (file, line number, kind) for a heading or a Cards line that cannot be read as one."""
    files = []
    for p in map(Path, paths):
        files += sorted(p.rglob("*.md")) if p.is_dir() else [p]
    cards, cites, faults = [], [], []
    for f in files:
        card, field, asked, column = None, None, 0, None
        for n, line in enumerate(f.read_text(encoding="utf-8-sig").splitlines(), 1):
            h = HEAD.match(line)
            if NEAR_HEAD.match(line) and not h:
                faults.append((f.name, n, "heading"))
            if QUESTION.match(line) or h:  # the question before this one ends here
                if asked:
                    faults.append((f.name, asked, "uncited"))
                asked = 0 if h else n
            if h:
                card = {"id": h.group(1), "version": int(h.group(2)), "file": f.name, "path": str(f), "line": n, "raw": [line]}
                cards.append(card)
                field = None
                continue
            if line.startswith("#") or line.startswith("<!--") or line.startswith("```"):
                card = None
            c, ids = CITE.match(line), None
            if c:
                ids, asked = [a or b for a, b in CITED.findall(c.group(1))], 0
            elif line.lstrip().startswith("|"):  # a question table: the ids in its Cards column are cites too
                cells = CELLS(line)
                if column is None:
                    column = next((i for i, x in enumerate(cells) if x.lower() in ("cards", "card", "tarjetas")), None)
                elif column < len(cells) and not set(cells[column]) <= set("-: "):
                    ids = [a or b for a, b in CITED.findall(cells[column])]
            else:
                column = None
            if ids is not None:
                cites += [(f.name, n, i) for i in ids]
                if not ids and not re.search(r"\bnone\b", line, re.I):  # "Cards: none" says so on purpose: the step is the tool's own
                    faults.append((f.name, n, "cite"))
            if card and line.startswith("Internal:"):  # a builder's note in shared/mentors/cards: never copied into a tool, a page or a spoken line
                card["Internal"], field = line[9:].strip(), None
                continue
            if card:
                card["raw"].append(line)
                m = FIELD.match(line)
                if m:
                    field = m.group(1)
                    card[field] = m.group(2).strip()
                elif field and line.strip():
                    card[field] += " " + line.strip()
        if asked:
            faults.append((f.name, asked, "uncited"))
    for c in cards:
        c["text"] = "\n".join(c.pop("raw")).strip()
    return cards, cites, faults


def card_problems(c, hashes):
    """The FIX lines for one card."""
    fix, where = [], "{} in {}".format(c["id"], c["file"])

    def add(label, text):
        fix.append((label, text, where))
    mentor, source = c.get("Mentor", ""), c.get("Source", "")
    program = source[len(mentor) + 1:].split(",")[0] if mentor and source.startswith(mentor + ",") else ""
    if sum(ch.isalnum() for ch in program) < 4 or GENERIC_PROGRAM.match(program.strip()):  # the mentor first, then a program or book with a real name
        add("source", "Write the Source line as: Mentor name, program or book, part. The mentor's name comes first and the program is named in full.")
    if c.get("Kind") not in KINDS:
        add("kind", "Kind must be one of: " + "; ".join(KINDS) + ".")
    if c.get("Quality") not in QUALITIES or not c.get("Quality note"):
        add("quality", "Quality must be exactly one of: " + "; ".join(QUALITIES) + ". Quality note says why.")
    if not c.get("Boundary"):
        add("boundary", "Add a Boundary line: what is the mentor's teaching and what is this tool's own structure.")
    n = len(c.get("Teaching", "").split())
    if n < 40 or n > 200:
        add("teaching", "Teaching has {} words. Write the paraphrase in 40 to 200 of our own words.".format(n))
    runs = [len((a or b).split()) for a, b in mt.QUOTED.findall(c["text"])] + [len("".join(m).split()) for m in MARKED.findall(c["text"])]
    block = sum(len(line.lstrip("> ").split()) for line in c["text"].splitlines() if line.lstrip().startswith(">"))
    if max(runs + [block]) > 12 or sum(n for n in runs if n >= 5) > 12 or windows(c["text"]) & hashes or AS_SPOKEN.search(c.get("Teaching", "")):
        add("quote", "A run of more than twelve words is quoted or copied from a source, or the card gives words as the mentor's own. Paraphrase it.")
    ours = [("card", "\n".join(c.get(k, "") for k in ("Title", "Source", "Quality note", "Teaching", "Boundary")))]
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
    cards, cites, faults = read(paths)
    fix, look, first = [FAULTS[kind] + ("{} line {}".format(f, n),) for f, n, kind in faults], [], {}
    if not cards:
        fix.append(("empty", "No lesson card was found here. A card starts with a line in the form '## Card: id (v1)'.", ", ".join(Path(p).name for p in paths)))
    for c in cards:
        fix += card_problems(c, hashes)
        if first.setdefault(c["id"], c) is not c and first[c["id"]]["path"] == c["path"]:
            fix.append(("twice", "This file holds the card {} twice. Keep one.".format(c["id"]), "{} line {}".format(c["file"], c["line"])))
        if first[c["id"]]["text"] != c["text"]:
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
    return mt.guarded(lambda: command(argv), "Check that each path holds markdown files saved as UTF-8 text, then run it again.")


def command(argv):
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
    mt.finish(main)
