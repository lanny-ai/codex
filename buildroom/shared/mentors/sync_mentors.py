#!/usr/bin/env python3
"""Copy the shared mentor scripts, the rules file and the lesson cards into the four tools that carry them.

    python3 shared/mentors/sync_mentors.py                 update every copy
    python3 shared/mentors/sync_mentors.py --check         change nothing; stop with an error naming each file that differs
    python3 shared/mentors/sync_mentors.py --skills DIR    work on another skills folder (a staging folder, or a test's copy)

shared/mentors is the one source. The scripts, mentor-rules.md and spanish.md are copied whole. A card file in a tool (references/cards-*.md)
keeps its own text, and the cards between its two marker lines are written from shared/mentors/cards in the order CARD_FILES gives:
    <!-- BEGIN cards -->
    <!-- END cards -->
A tool that is not on disk is skipped. A whole copy edited in a tool (newer than the shared file and different) is refused.
"""
import sys
sys.dont_write_bytecode = True  # noqa: E402
from pathlib import Path  # noqa: E402

SRC = Path(__file__).resolve().parent
BASE = SRC.parents[1]
sys.path.insert(0, str(SRC))
import mentor_cards  # noqa: E402

SKILLS = ["buildroom-year-plan", "buildroom-brian-tracy", "buildroom-jack-canfield", "buildroom-harv-eker"]
SCRIPTS = ["mentor_cards.py", "mentor_text.py", "mentor_guard.py", "mentor_more.py", "mentor_log.py", "mentor_run.py"]
RULES = ["mentor-rules.md", "spanish.md"]  # copied whole into each tool's references
START, END = "<!-- BEGIN cards -->", "<!-- END cards -->"
# skill: {card file in references/: [card ids, in order]}. Each tool's rows are added in the milestone that builds the tool.
CARD_FILES = {
    "buildroom-year-plan": {  # copies only: My Year Plan has no card of its own
        "cards-now-purpose.md": ["jc-positive-past", "bt-review-questions", "jc-life-purpose"],
        "cards-goals.md": ["jc-seven-areas", "jc-how-much-by-when", "jc-breakthrough-goal", "jc-101-goals", "bt-ten-goals", "bt-one-major-goal"],
        "cards-plan.md": ["bt-goal-plan-sheet", "bt-law-of-three", "bt-standing-closer"],
        "cards-jars.md": ["harv-jars-1", "harv-jars-2", "harv-jars-3"],
        "cards-practice.md": ["bt-frog-first", "bt-plan-in-advance", "jc-rule-of-5", "jc-weekly-review"],
    },
    "buildroom-brian-tracy": {
        "cards-frog.md": ["bt-plan-in-advance", "bt-night-before-list", "bt-consequences", "bt-abcde", "bt-law-of-three", "bt-frog-first", "bt-standing-closer"],
        "cards-audit.md": ["bt-zero-based", "bt-zero-based-areas", "bt-after-a-no", "bt-stop-doing", "bt-standing-closer"],
    },
    "buildroom-jack-canfield": {
        "cards-reframe.md": ["jc-ero-formula", "jc-three-responses", "jc-day5-exercise", "jc-excuses-into-action"],
        "cards-asking.md": ["jc-how-to-ask", "jc-ask-exercise", "jc-next", "jc-before-after", "jc-feedback-1-to-10"],
    },
    "buildroom-harv-eker": {  # one file for each of the twelve lessons, three cards each; harv-jars-1 is in two of them
        "cards-direction.md": ["harv-clearing-1", "harv-mission-1", "harv-vision-1"],
        "cards-focus.md": ["harv-falseself-1", "harv-mindfrick-1", "harv-unconditional-1"],
        "cards-blueprint.md": ["harv-blueprint-1", "harv-conditioning-1", "harv-declarations-mm-1"],
        "cards-jars.md": ["harv-jars-1", "harv-jars-2", "harv-jars-3"],
        "cards-idea.md": ["harv-idea-1", "harv-idea-2", "harv-idea-3"],
        "cards-offer.md": ["harv-offer-1", "harv-offer-2", "harv-offer-3"],
        "cards-marketing.md": ["harv-marketing-1", "harv-marketing-2", "harv-marketing-3"],
        "cards-negotiation.md": ["harv-negotiation-1", "harv-negotiation-2", "harv-negotiation-3"],
        "cards-workshop.md": ["harv-workshop-1", "harv-workshop-2", "harv-workshop-3"],
        "cards-leadership.md": ["harv-leadership-1", "harv-leadership-2", "harv-leadership-3"],
        "cards-weekly.md": ["harv-jars-1", "harv-declarations-1", "harv-accountability-1"],
        "cards-habit.md": ["harv-habit-1", "harv-declarations-2", "harv-action-1"],
    },
}


def with_cards(path, ids, blocks):
    """The card file's text with the listed cards between its markers."""
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
        raise SystemExit("ERROR {} needs exactly one line '{}' and, below it, one line '{}'.".format(path, START, END))
    gone = [i for i in ids if i not in blocks]
    if gone:
        raise SystemExit("ERROR {} lists {}, and shared/mentors/cards has no such card.".format(path, ", ".join(gone)))
    return text.split(START)[0] + START + "\n\n" + "\n\n".join(blocks[i] for i in ids) + "\n\n" + END + text.split(END, 1)[1]


def sync(skills, check=False, cards=None, card_files=None):
    """Update (or only compare) every copy under the skills folder. Returns the files that differed."""
    card_files = CARD_FILES if card_files is None else card_files
    blocks = {c["id"]: c["text"] for c in mentor_cards.read([cards or SRC / "cards"])[0]}
    stale = []
    for s in SKILLS:
        if not (skills / s).is_dir():
            continue
        for a, b in [(SRC / f, skills / s / "scripts" / f) for f in SCRIPTS] + [(SRC / f, skills / s / "references" / f) for f in RULES]:
            if not b.is_file() or b.read_bytes() != a.read_bytes():
                stale.append(b)
                if not check:
                    if b.is_file() and b.stat().st_mtime > a.stat().st_mtime:
                        raise SystemExit("ERROR {} was edited in the skill. Move the change into shared/mentors/{}, then run this again.".format(b, a.name))
                    b.parent.mkdir(parents=True, exist_ok=True)
                    b.write_bytes(a.read_bytes())
        for name, ids in card_files.get(s, {}).items():
            path = skills / s / "references" / name
            new = with_cards(path, ids, blocks)
            if new != path.read_text(encoding="utf-8"):
                stale.append(path)
                if not check:
                    path.write_text(new, encoding="utf-8")
    return stale


def main(argv):
    rest = [a for a in argv if a != "--check"]
    if rest and (rest[0] != "--skills" or len(rest) != 2 or not Path(rest[1]).is_dir()):  # a plain line, never a traceback
        raise SystemExit("ERROR --skills needs a folder that is there, and nothing else is understood. Run: python3 shared/mentors/sync_mentors.py [--check] [--skills DIR]")
    skills = Path(rest[1]) if rest else BASE / "skills"
    stale = sync(skills, "--check" in argv)
    if "--check" in argv and stale:
        raise SystemExit("ERROR these differ from shared/mentors: " + ", ".join(str(p) for p in stale) + ". Run: python3 shared/mentors/sync_mentors.py")


if __name__ == "__main__":
    main(sys.argv[1:])
