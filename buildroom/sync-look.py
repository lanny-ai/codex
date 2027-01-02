"""Copy the one page look (shared/look/look.py) into every script that makes a page, between its two markers.

    python3 sync-look.py           update every copy, then hand show_page.py and the page guide to the skills in SHOW
    python3 sync-look.py --check   change nothing; stop with an error when a copy differs

TO GIVE A TEXT-ONLY SKILL A PAGE (nothing in shared/look needs to change)
  1. Add the skill's name to SHOW below and run: bash build-skills.sh dist
     That puts scripts/show_page.py and references/page-guide.md in the skill. The guide carries the connector's set-up line.
  2. In its SKILL.md, where the deliverable is handed over, add about three lines: read references/page-guide.md, which
     picture opens the page and what fills it, which sections follow, and that a chat with no folder gets the text in chat.
     Say "for": "customer" there when a customer will see the page. skills/buildroom-ops-dashboard/SKILL.md, Phase 6, is the model.
  3. Add a test that builds the page from a made-up example with that skill's real fields, blanks included.
  4. Run: python3 tests/look/run_tests.py, the skill's own suite, tests/connector, then python3 build-brand.py --check

TO MOVE A SCRIPT THAT ALREADY MAKES A PAGE TO THIS LOOK
  1. Put the two marker lines below in it, delete its own CSS, page(), escaping and any other name the look brings, then run this.
  2. Build the body from hero(), figs(), moves(), checklist(), pieces(), talk(), answers(), table(), prose() and footer(), and
     return page(title, body, lang, script, css). Its own picture goes in hero(picture=...), its own CSS in css, colors only as
     var(--cyan), var(--red) and the other tokens. For a customer's page pass theme=brand(path) to hero, footer and page.
  3. To reuse one of the pictures, list the skill in SHOW, import show_page beside the script and call
     x = show_page.picture({"block": "ladder", ...}, lang, today): x["html"] and x["key"] go to hero(), x["css"] and x["script"] to page().

A script takes part by holding these two lines, near the top, after its own imports:
    # BEGIN page look
    # END page look
A name the look brings (page, E, hero, table ...) must not be defined again in that script: this stops and says which.
"""
import ast, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
START, END = "# BEGIN page look", "# END page look"
# The skills that carry show_page.py. Add a skill here and rebuild; nothing else hands it over.
SHOW = ["buildroom-ops-dashboard",
        "buildroom-boardroom",
        # the tools that help a member sell
        "buildroom-copy-engine", "buildroom-signature-offer", "buildroom-leadgen", "buildroom-ideal-client-avatar", "buildroom-offer-page-copy", "buildroom-funnel-map",
        "buildroom-audience-insight", "buildroom-positioning-messaging", "buildroom-decision-machine", "buildroom-lead-capture", "buildroom-offer-deep-dive", "buildroom-sales-script",
        "buildroom-funnel-scorecard", "buildroom-compass", "buildroom-proof-engine",
        # the tools that hand over text
        "buildroom-continuity", "buildroom-finish-it", "buildroom-book-builder", "buildroom-build-it", "buildroom-video-director", "buildroom-triage", "buildroom-sop-creator",
        "buildroom-company-blueprint", "buildroom-hiring-kit", "buildroom-training-docs", "buildroom-event-launcher", "buildroom-webinar-builder", "buildroom-brainstorm",
        "buildroom-brainstorm-capture", "buildroom-agent-forge", "buildroom-obsidian", "buildroom-source-watcher",
        # the mentor tools
        "buildroom-year-plan", "buildroom-brian-tracy", "buildroom-jack-canfield", "buildroom-harv-eker"]


def names(src):
    out = set()
    for n in ast.parse(src).body:
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, ast.Assign):
            out |= {t.id for x in n.targets for t in ast.walk(x) if isinstance(t, ast.Name)}
    return out


def with_look(path, look):
    src = path.read_text(encoding="utf-8")
    if src.count(START + "\n") != 1 or src.count("\n" + END) != 1 or src.index(START + "\n") > src.index("\n" + END):
        raise SystemExit(f"ERROR {path.relative_to(BASE)} needs exactly one line '{START}' and, below it, one line '{END}'.")
    top, rest = src.split(START + "\n")[0], src.split("\n" + END, 1)[1]
    clash = names(look) & (names(top) | names(rest))
    if clash:
        raise SystemExit(f"ERROR {path.relative_to(BASE)} defines {', '.join(sorted(clash))}, which the page look also brings. Remove or rename its own.")
    return src, top + START + "\n" + look + END + rest


def main():
    check, stale = "--check" in sys.argv[1:], []
    look = (BASE / "shared/look/look.py").read_text(encoding="utf-8")
    hosts = [p for d in ("shared", "skills") for p in sorted((BASE / d).rglob("*.py")) if "node_modules" not in p.parts and p.name != "look.py" and START + "\n" in p.read_text(encoding="utf-8")]
    copies = [(BASE / "shared/look/show_page.py", BASE / f"skills/{s}/scripts/show_page.py") for s in SHOW] + [(BASE / "shared/look/PAGE-GUIDE.md", BASE / f"skills/{s}/references/page-guide.md") for s in SHOW]
    whole = {p.name for p in (BASE / "shared").rglob("*.py")}          # shared files that build-skills.sh copies into a skill whole
    for p in hosts:
        if BASE / "skills" in p.parents and p.name in whole:
            continue
        old, new = with_look(p, look)
        if old != new:
            stale.append(p)
            if not check:
                p.write_text(new, encoding="utf-8")
    for a, b in copies:
        if not b.is_file() or b.read_bytes() != a.read_bytes():
            stale.append(b)
            if not check:
                if b.is_file() and b.stat().st_mtime > a.stat().st_mtime and a not in stale:
                    raise SystemExit(f"ERROR {b.relative_to(BASE)} was edited in the skill. Move the change into {a.relative_to(BASE)}, then rebuild.")
                b.parent.mkdir(parents=True, exist_ok=True)
                b.write_bytes(a.read_bytes())
    if check and stale:
        raise SystemExit("ERROR these differ from shared/look: " + ", ".join(str(p.relative_to(BASE)) for p in stale) + ". Run: python3 sync-look.py")


if __name__ == "__main__":
    main()
