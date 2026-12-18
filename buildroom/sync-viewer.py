"""Generate the offline viewer's section registry from the guide's bilingual catalog."""
import argparse
import json
from pathlib import Path

root = Path(__file__).resolve().parent
guide = (root / "connector/guide.html").read_text(encoding="utf8")
viewer = root / "rollout/Business_File_Viewer.html"


def catalog(key):
    return json.loads(guide.split("const "+key+" = ",1)[1].split(";\n",1)[0])


def generate():
    tools = {t[1]: t for t in catalog("TOOLS")}
    registry = catalog("SECTIONS")
    sequences = catalog("SEQUENCES")
    sections = sorted(n for group in sequences for n in group["secs"])
    if sections != [i for i in range(1,27) if i != 8]:
        raise ValueError("Each section except the session log belongs in one sequence")
    for n,row in registry.items():
        slug = row.pop("slug")
        if slug:
            row.setdefault("skill",tools[slug][2])
            row["say"] = catalog("ENTRY")[0][1] if n=="1" else tools[slug][3]
        else:
            row["say"] = ""
    def js(value):
        return json.dumps(value, ensure_ascii=False, separators=(",",":")).replace("<",r"\u003c")
    def record(row):
        keys = ("t","skill","say","req","soft")
        return "{" + ",".join(k+":"+js(row[k]) for k in keys if k in row) + "}"
    rows = ",\n".join("  "+k+":"+record(v) for k,v in registry.items())
    seq = ",\n".join("  "+js(group) for group in sequences)
    return f"const REG={{\n{rows}\n}};\nconst SEQ=[\n{seq}\n];\n"


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    opts = parser.parse_args()
    original = viewer.read_text(encoding="utf8")
    updated = original[:original.index("const REG=")] + generate() + original[original.index("const GOALS="):]
    if original != updated:
        if opts.check:
            raise SystemExit("Viewer is out of date. Run python3 sync-viewer.py")
        viewer.write_text(updated,encoding="utf8")
