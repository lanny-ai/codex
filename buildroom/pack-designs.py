#!/usr/bin/env python3
"""Pack the Website Design Studio's starting designs (assets/designs/*.html) into scripts/designs.py, because the connector's
one set-up command saves scripts only.   python3 pack-designs.py [--check]"""
import json, sys
from pathlib import Path

S = Path(__file__).resolve().parent / "skills/buildroom-website-design-studio"
D = S / "assets/designs"


def packed():
    idx = json.loads((D / "designs.json").read_text(encoding="utf-8"))
    ids = [d["id"] for d in idx["designs"]]
    if sorted(ids) != sorted(p.stem for p in D.glob("*.html")):
        sys.exit("designs.json and the pages in assets/designs do not list the same designs")
    pages = "".join(f"    {json.dumps(i)}: r'''{(D / (i + '.html')).read_text(encoding='utf-8')}''',\n" for i in ids)
    return ('"""The starting designs, packed by pack-designs.py from assets/designs. Do not edit this copy."""\n'
            f"INDEX = r'''{(D / 'designs.json').read_text(encoding='utf-8')}'''\nPAGES = {{\n{pages}}}\n")


if __name__ == "__main__":
    out, new = S / "scripts/designs.py", packed()
    if "--check" in sys.argv:
        sys.exit(0 if out.is_file() and out.read_text(encoding="utf-8") == new else "scripts/designs.py is out of date. Run python3 pack-designs.py")
    out.write_text(new, encoding="utf-8")
    print(f"Packed {len(json.loads((D / 'designs.json').read_text())['designs'])} designs.")
