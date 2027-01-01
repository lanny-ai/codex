#!/usr/bin/env python3
"""Builds the fixtures the mentor suite reads from the private research notes. Run by a builder, never by the suite.

    python3 tests/mentors/make_fixtures.py [--research DIR]

fixtures/quoted-windows.json holds the SHA-256 hash of every run of thirteen words inside the quoted phrases of the
research notes on each mentor (the files named *-sources.md). It holds no words, so nothing of a source reaches this
repository. mentor_cards.py check --windows refuses a card that repeats one of those runs.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "shared" / "mentors"))
import mentor_cards, mentor_text  # noqa: E402


def main(argv):
    research = Path(argv[argv.index("--research") + 1]) if "--research" in argv else ROOT.parent / "builds" / "mentor-sessions" / "research"
    notes = sorted(research.glob("*-sources.md"))
    if not notes:
        print("No research notes named *-sources.md in {}. The fixture was left as it is.".format(research))
        return 2
    hashes, phrases = set(), 0
    for f in notes:
        for a, b in mentor_text.QUOTED.findall(f.read_text(encoding="utf-8")):
            found = mentor_cards.windows(a or b)
            phrases += bool(found)
            hashes |= found
    out = HERE / "fixtures" / "quoted-windows.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"about": "SHA-256 of every run of {} words in the quoted phrases of the research notes. No words are stored.".format(mentor_cards.WINDOW),
                               "window": mentor_cards.WINDOW, "notes": len(notes), "phrases": phrases, "hashes": sorted(hashes)}, indent=1) + "\n", encoding="utf-8")
    print("Wrote {}: {} hashes from {} long quoted phrases in {} notes.".format(out.name, len(hashes), phrases, len(notes)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
