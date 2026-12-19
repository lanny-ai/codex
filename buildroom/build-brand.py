#!/usr/bin/env python3
"""Build another brand of Build Room OS from the Build Room source.

    python3 buildroom/build-brand.py                     # builds buildroom/dist/studio from brand/studio.json
    python3 buildroom/build-brand.py --check             # build, then fail if anything leaked
    python3 buildroom/build-brand.py --out DIR --brand buildroom/brand/studio.json

The Build Room source is the single source of truth and is only ever read here. The output is a
complete, separate tree (its own skills, connector and tests) made by applying the brand file:

    1. include / omit   which source files take part
    2. edits            exact pieces of source text reworded or dropped for this brand (the live-program
                        audit). An edit that no longer matches the source stops the build, so a change
                        to Build Room wording cannot slip through unreviewed.
    2b. overlay         files and changes that exist for this brand only (for Studio: payment to access).
                        They are written in Build Room's own words and go through the same rules. A change
                        that no longer fits the Build Room file it changes stops the build.
                        An overlay file listed under "verbatim" is copied as it is, with no rules, because it
                        names Build Room on purpose (Studio's upgrade offer). The leak check reads it only
                        with the forbidden entries marked "verbatim": true.
    3. keep             names that must not change, hidden from the rules below
    4. rules            the renames and wording, applied in order to every file and every path

Every text file gets the same keep list and rules, so two files that agreed before still agree after
(a test and the script it tests, a page and the server behind it). The few rules marked with "files"
apply to those source files only. Standard library only.
"""
import argparse, fnmatch, json, os, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
SKIP_DIRS = {"__pycache__", ".git", "dist", "node_modules"}
MASK = "\u0001{}\u0002"


def fail(msg):
    print("ERROR " + msg, file=sys.stderr)
    raise SystemExit(1)


class Brand:
    def __init__(self, path):
        self.path = Path(path)
        d = json.loads(self.path.read_text(encoding="utf-8"))
        self.d = d
        self.name = d["brand"]
        self.include = d["include"]
        self.omit = [o["path"] for o in d.get("omit", [])]
        self.keep = [re.compile(k["pattern"]) for k in d.get("keep", [])]
        # (pattern, replacement, source-file glob or None). A rule with "files" applies to those source files only.
        self.rules = [(re.compile(r["find"], re.M), r["to"], r.get("files")) for r in d["rules"] if "find" in r]
        self.rules += [(re.compile(re.escape(a), re.I), b, None) for a, b in d.get("colors", {}).get("replace", {}).items()]
        self.edits = d.get("edits", [])
        self.overlay = d.get("overlay") or {}
        self.verbatim = [v["path"] for v in self.overlay.get("verbatim", [])]
        as_list = lambda v: [v] if isinstance(v, str) else list(v)
        self.forbidden = [(re.compile(f["pattern"], re.I if f.get("ignore_case", True) else 0), as_list(f.get("where", "*")),
                           as_list(f.get("except", [])), f["why"]) for f in d.get("forbidden", [])]
        self.forbidden_verbatim = {f["why"] for f in d.get("forbidden", []) if f.get("verbatim") is True}

    def omitted(self, rel):
        return any(fnmatch.fnmatch(rel, o) or rel.startswith(o.rstrip("/") + "/") for o in self.omit)

    def mask(self, text):
        """Hide every kept name behind a placeholder. Returns (text, the hidden pieces)."""
        held = []

        def hide(m):
            held.append(m.group(0))
            return MASK.format(len(held) - 1)
        for k in self.keep:
            text = k.sub(hide, text)
        return text, held

    @staticmethod
    def unmask(text, held):
        return re.sub("\u0001(\\d+)\u0002", lambda m: held[int(m.group(1))], text)

    def reword(self, text, src=None):
        """Apply the keep list and the rules. src is the source path, for rules limited to certain files."""
        text, held = self.mask(text)
        for rx, to, files in self.rules:
            if files is None or (src and any(fnmatch.fnmatch(src, g) for g in ([files] if isinstance(files, str) else files))):
                text = rx.sub(to, text)
        return self.unmask(text, held)


def source_files(brand):
    """Every file that takes part, as paths relative to the repository root."""
    out = []
    for inc in brand.include:
        p = REPO / inc
        if p.is_file():
            out.append(inc)
        elif p.is_dir():
            for root, dirs, files in os.walk(p):
                dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
                out += [str((Path(root) / f).relative_to(REPO)) for f in sorted(files) if not f.endswith(".pyc") and f != ".DS_Store"]
        else:
            fail(f"{brand.path.name}: include path not found: {inc}")
    return [f for f in dict.fromkeys(out) if not brand.omitted(f)]


def read_patch(text):
    """A unified diff as {path: [(old lines, new lines, line it expected to start at)]}. Changes to existing
    files only: a brand's own new files live in its overlay folder."""
    out, path, hunk = {}, None, None
    for line in text.splitlines():
        if line.startswith("+++ "):
            path = line[4:].strip()
            path = path[2:] if path.startswith("b/") else path
            out[path] = []
        elif line.startswith("@@") and path:
            m = re.match(r"@@ -(\d+)", line)
            hunk = ([], [], int(m.group(1)) if m else 1)
            out[path].append(hunk)
        elif hunk is not None and line[:1] in (" ", "-", "+") and not line.startswith(("--- ", "+++ ")):
            if line[0] in " -":
                hunk[0].append(line[1:])
            if line[0] in " +":
                hunk[1].append(line[1:])
        elif not line.startswith("\\"):
            hunk = None if line.startswith(("diff ", "index ", "--- ")) else hunk
    return out


def apply_patch(path, text, hunks):
    """Apply one file's hunks. Each must match the source exactly, at the place nearest to where it expected
    to be; if it matches nowhere the build stops, so a change to the Build Room file cannot be lost."""
    lines = text.split("\n")
    shift = 0
    for old, new, start in hunks:
        want = start - 1 + shift
        spots = [i for i in range(len(lines) - len(old) + 1) if lines[i:i + len(old)] == old]
        if not spots:
            fail(f"an overlay change no longer fits the Build Room file.\n  file: {path}\n  near line {start}: {(old[:1] or [''])[0][:120]!r}\n"
                 "The Build Room file changed there. Redo this change against the new file and save the patch again.")
        i = min(spots, key=lambda x: abs(x - want))
        lines[i:i + len(old)] = new
        shift += len(new) - len(old)
    return "\n".join(lines)


OVERLAY_PICTURES = {".jpg", ".jpeg", ".png", ".webp"}


def apply_overlay(brand, files, texts):
    """Add the brand's own files and apply its own changes. Returns (files added, changes applied)."""
    folder = brand.overlay.get("folder")
    if not folder:
        return 0, 0
    root = REPO / folder
    added = 0
    for dirpath, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for n in sorted(names):
            src = Path(dirpath) / n
            rel = str(src.relative_to(root))
            if src.suffix == ".patch" and src.parent == root:
                continue
            if rel in texts or rel in files:
                fail(f"the overlay file {rel} already exists in Build Room. Change it with a patch, not a second copy.")
            try:
                texts[rel] = src.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                # A picture made for this brand. It is copied as it is: no rule can reword a picture, so whoever adds
                # one looks at it first. Build Room's own non-text files are still refused in build().
                if src.suffix.lower() not in OVERLAY_PICTURES:
                    fail(f"the overlay file {rel} is not text and not a picture ({', '.join(sorted(OVERLAY_PICTURES))}).")
                brand.overlay_pictures[rel] = src
            files.append(rel)
            brand.overlay_modes[rel] = src
            added += 1
    changed = 0
    for pf in sorted(root.glob("*.patch")):
        for path, hunks in read_patch(pf.read_text(encoding="utf-8")).items():
            if path not in texts:
                fail(f"{pf.name} changes {path}, which is not part of this brand's build.")
            texts[path] = apply_patch(path, texts[path], hunks)
            changed += len(hunks)
    return added, changed


def apply_edits(brand, files, texts):
    """Apply each edit to the source text of the files it names. Returns the number of replacements."""
    done = 0
    for e in brand.edits:
        targets = [f for f in files if f in texts and any(fnmatch.fnmatch(f, g) for g in ([e["file"]] if isinstance(e["file"], str) else e["file"]))]
        if not targets:
            fail(f"edit matches no file: {e['file']}  ({e.get('why', '')})")
        for f in targets:
            n = texts[f].count(e["find"])
            if n == 0:
                fail(f"edit no longer matches the source.\n  file: {f}\n  text: {e['find'][:160]!r}\n  why:  {e.get('why', '')}\n"
                     "The Build Room wording changed. Read the new wording and update this edit in the brand file.")
            if e.get("count", "any") != "any" and n != e["count"]:
                fail(f"edit expected {e['count']} match(es) and found {n}: {f}: {e['find'][:120]!r}")
            texts[f] = texts[f].replace(e["find"], e["to"])
            done += n
    return done


def build(brand, out):
    out = Path(out).resolve()
    if out == REPO or REPO in out.parents and out.relative_to(REPO).parts[:2] != ("buildroom", "dist"):
        fail(f"refusing to write inside the repository outside buildroom/dist: {out}")
    files = source_files(brand)
    texts, binaries = {}, []
    for f in files:
        raw = (REPO / f).read_bytes()
        try:
            texts[f] = raw.decode("utf-8")
        except UnicodeDecodeError:
            binaries.append(f)
    brand.overlay_modes, brand.overlay_pictures, brand.verbatim_out = {}, {}, set()
    missing = [v for v in brand.verbatim if not (REPO / brand.overlay.get("folder", "") / v).is_file()]
    if missing:
        fail(f"verbatim file(s) not in the overlay folder: {', '.join(missing)}")
    added, changed = apply_overlay(brand, files, texts)
    edits = apply_edits(brand, files, texts)
    if out.exists():
        shutil.rmtree(out)
    seen = {}
    for f in files:
        dest_rel = brand.reword(f)
        if dest_rel in seen:
            fail(f"two source files land on the same path: {seen[dest_rel]} and {f} -> {dest_rel}")
        seen[dest_rel] = f
        dest = out / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if f in texts and f in brand.verbatim:
            if f not in brand.overlay_modes:
                fail(f"{f} is listed as verbatim but is not one of the brand's own overlay files. Only those can skip the rules.")
            dest.write_bytes(texts[f].encode("utf-8"))
            brand.verbatim_out.add(dest_rel)
        elif f in texts:
            dest.write_bytes(brand.reword(texts[f], f).encode("utf-8"))
        elif f in brand.overlay_pictures:
            shutil.copyfile(brand.overlay_pictures[f], dest)
        else:
            fail(f"{f} is not a text file, so its wording cannot be checked. Leave it out in the brand file (omit), with the reason.")
        shutil.copymode(brand.overlay_modes.get(f, REPO / f), dest)
    return {"files": len(files), "binary": binaries, "edits": edits, "out": str(out), "overlay_files": added, "overlay_changes": changed}


def leaks(brand, out):
    """Every forbidden pattern found in the output: [(path, line number, why, the line)]. Kept names are not leaks."""
    out = Path(out)
    found = []
    for root, dirs, files in os.walk(out):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(files):
            p = Path(root) / name
            rel = str(p.relative_to(out))
            rules = [(rx, why) for rx, where, skip, why in brand.forbidden
                     if any(fnmatch.fnmatch(rel, w) for w in where) and not any(fnmatch.fnmatch(rel, x) for x in skip)
                     and (rel not in getattr(brand, "verbatim_out", ()) or why in brand.forbidden_verbatim)]
            masked_rel, _ = brand.mask(rel)
            for rx, why in rules:
                if rx.search(masked_rel):
                    found.append((rel, 0, why, rel))
            try:
                text = p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            masked, _ = brand.mask(text)
            for i, line in enumerate(masked.splitlines(), 1):
                for rx, why in rules:
                    if rx.search(line):
                        found.append((rel, i, why, Brand.unmask(line, _).strip()[:200]))
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build another brand of Build Room OS from the Build Room source.")
    ap.add_argument("--brand", default=str(HERE / "brand" / "studio.json"))
    ap.add_argument("--out", default=None, help="output folder (default: buildroom/dist/<brand>)")
    ap.add_argument("--check", action="store_true", help="after building, fail if any forbidden wording is in the output")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    brand = Brand(a.brand)
    out = a.out or str(HERE / "dist" / brand.name)
    r = build(brand, out)
    if not a.quiet:
        print(f"built {brand.name}: {r['files']} files, {r['edits']} audited edits applied, "
              f"{r['overlay_files']} own file(s) and {r['overlay_changes']} own change(s) added, in {r['out']}")
    if a.check:
        found = leaks(brand, out)
        for rel, line, why, text in found[:200]:
            print(f"LEAK  {rel}:{line}: {why}: {text}")
        if found:
            print(f"{len(found)} leak(s). Fix them in the brand file (a rule, an edit or an omit), never in the output.")
            return 1
        if not a.quiet:
            print("no leaks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
