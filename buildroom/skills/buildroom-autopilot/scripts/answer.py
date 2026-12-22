#!/usr/bin/env python3
"""One answer, filled in across many Autopilot drafts. Preview, the member's yes to that preview, apply, undo.

Run from the folder that holds the Business File:
  answer.py list
        what the drafts are waiting for, most asked for first, in the words the drafts use
  answer.py preview --for "A booking link" --answer "https://..." [--also "a link to book"] [--include FILE]
        what would change, file by file, and an ID for exactly that. Writes nothing.
  answer.py apply ... --approve ID      the same words as the preview, once the member has said yes to it
  answer.py undo                        puts back every file nobody has edited since, and keeps the edited ones

It changes only the marked gap, [needs you: ...], and never a word around it. A draft that holds a different link is
held for the member to look at; --include takes it in after they have. A file that changed after the preview stops the
apply, so nobody approves what they did not see. Nothing here goes online, publishes or sends. Standard library only.
"""
import argparse, hashlib, json, os, re, shutil, sys, tempfile, unicodedata
from datetime import date, datetime
from pathlib import Path

# BEGIN vault policy
"""Embedded in standalone helpers by sync-vault.py. Keep these functions dependency-free."""
import re
from pathlib import Path

SETTING = re.compile(r"^\s*(?:[-*]\s*)?\**\s*(sessions may read my notes|never read|session notes)\s*\**\s*:\s*\**\s*(.*?)\s*$", re.I)


def settings(root):
    out = {"read": "ask", "never": [], "notes": None}
    rules = root / "VAULT.md"
    closed = {"read": "never", "never": [], "notes": "off", "broken": True}  # rules nobody can read: open nothing
    if rules.is_symlink():
        return closed
    try:
        text = rules.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return out
    except (OSError, UnicodeError):
        return closed
    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = SETTING.match(line)
        if not m:
            if re.match(r"^[\s*#-]*never read\b", line, re.I):
                return closed
            continue
        key, val = m.group(1).lower(), m.group(2).strip().strip("`").strip()
        low = val.lower()
        if key == "sessions may read my notes":
            if low in ("never", "no", "off"):
                out["read"] = "never"
            elif out["read"] != "never":
                out["read"] = "always" if low == "always" else "ask"
        elif key == "never read":
            if not val:
                continue
            for raw in re.split(r"[,;]", val):
                name = raw.strip().strip("`").replace(chr(92), "/").strip("/")
                if name.lower() in ("none", "nothing"):
                    continue
                if not name or ".." in Path(name).parts or any(c in name for c in "*?[]"):
                    return closed
                out["never"].append(Path(name).as_posix())
        elif key == "session notes":
            out["notes"] = "off" if low.startswith(("off", "no", "never")) else "on" if low in ("on", "yes") else None
    return out


def vault_blocked(path, writing=False, work=False):
    """Is this file or folder off limits? Every VAULT.md above it counts, so choosing a subfolder never skips a rule.
    A shortcut (symlink) inside a vault is never followed. A shortcut above the vault is normal (a synced folder such
    as Dropbox can be one), so the rules are read at the real place it leads to.
    work=True is for the member's own Business File, drafts and saved place, named by them or made by a session, never
    for looking through notes: "Sessions may read my notes" and "Session notes" are about notes, so they do not count
    there. A folder under "Never read", a shortcut, and rules that cannot be read still block it."""
    import os
    p = Path(os.path.abspath(path))
    inside = False
    for parent in reversed([p, *p.parents]):
        if inside and parent.is_symlink():
            return True
        inside = inside or parent.is_dir() and any((parent / x).exists() or (parent / x).is_symlink() for x in (".obsidian", "VAULT.md"))
    p = Path(os.path.realpath(p))
    for parent in reversed([p, *p.parents]):
        if not parent.is_dir():
            continue
        rule = parent / "VAULT.md"
        if not rule.exists() and not rule.is_symlink():
            continue
        policy = settings(parent)
        if policy.get("broken") or not work and ((writing and policy["notes"] == "off") or (not writing and policy["read"] == "never")):
            return True
        rel = p.relative_to(parent).as_posix().casefold()
        for item in policy["never"]:
            name = item.casefold()
            if name in rel.split("/") or rel == name or rel.startswith(name + "/"):
                return True
    return p.is_file() and p.stat().st_nlink > 1
# END vault policy

RUN, DRAFTS, SAVED = "autopilot/run.json", "autopilot/drafts/", "autopilot/answer-backups"
BF = "BUILDROOM_BUSINESS_FILE.md"
MARKER = re.compile(r"\[needs you:\s*([^\]\[]+?)\s*\]", re.I)
NEEDS_LIST = re.compile(r"what this draft still needs from you", re.I)
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]?\]\s+)?(.*?)\s*$")
FIELD = re.compile(r"^(- \*\*How someone books or buys[^*\r\n]*:\*\*)[ \t]*(.*?)[ \t]*(?=\r?$)", re.M)
BOOKING = re.compile(r"\b(book|booking|bookings|reservas?|reservar|citas?|agendar)\b")
LINK = re.compile(r"(?:https?://|\bwww\.)[^\s<>\"'|\]]+|(?<![\w@./-])(?:[a-z0-9-]+\.)+(?:com|net|org|io|co|me|app|page|link|biz|us|site|shop)/[^\s<>\"'|\]]+", re.I)
SKIP = {"a", "an", "the", "your", "my", "un", "una", "el", "la", "tu", "mi"}
SAME = {"url": "link", "enlace": "link", "liga": "link"}


def key(text):
    """The words of a gap, so "Your booking link." and "a booking URL" are the same gap."""
    flat = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return " ".join(SAME.get(w, w) for w in re.findall(r"[a-z0-9]+", flat) if w not in SKIP)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def as_bytes(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def place(root, name):
    """A file of the run, or the Business File. Never through a shortcut, never off limits, never outside the folder."""
    name = str(name).replace("\\", "/")
    parts = name.split("/")
    if ".." in parts or not (name in (RUN, BF) or name.startswith(DRAFTS)):
        raise ValueError("it is not one of this run's drafts")
    here = root
    for part in parts:
        here = here / part
        if here.is_symlink():
            raise ValueError("it is a shortcut to another place")
    if vault_blocked(here, work=True):
        raise ValueError("VAULT.md puts it off limits")
    if not here.is_file():
        raise ValueError("it is not there. It may have been moved or renamed")
    return here


def replace(path, data):
    """Write beside the file, then swap, so a stop half way never leaves half a draft."""
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        if path.exists():
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def read_run(root):
    run = json.loads(place(root, RUN).read_bytes())
    if not isinstance(run, dict) or not isinstance(run.get("steps"), list):
        raise ValueError(RUN + " is not a run Autopilot wrote.")
    return run


def drafted(run):
    return [s for s in run["steps"] if isinstance(s, dict) and s.get("status") in ("drafted", "partial")]


def outputs(step):
    return [str(o).replace("\\", "/") for o in step.get("outputs") or []]


def link_id(url):
    """The same link however it is written: http or https, www or not, a slash or a full stop at the end."""
    return re.sub(r"^(https?://)?(www\.)?", "", url.strip().rstrip(".,;:!?)*_/"), flags=re.I).casefold()


def check_answer(text):
    text = (text or "").strip()
    if not text:
        raise ValueError("Give the answer in the member's own words.")
    if len(text) > 300 or re.search(r"[\r\n\[\]]", text):
        raise ValueError("One line, under 300 characters, with no square brackets. A longer answer goes in by hand.")
    if re.match(r"(?i)https?:|www\.", text) or LINK.fullmatch(text):
        if not re.fullmatch(r"https://(?:[a-z0-9-]+\.)+[a-z]{2,}(?::\d+)?(?:[/?#][A-Za-z0-9._~%:/?&=+#@!$*,;-]*)?", text, re.I):
            raise ValueError("Use the full public address, starting with https://")
        if "/mcp/" in text.lower() or re.search(r"(?i)[?&#](token|key|api_?key|secret|password|access_token)=", text):
            raise ValueError("That address carries a private key or token, so it never goes on a page.")
        return text, True
    return text, False


def fill(text, wanted, answer):
    """The draft with the gap filled, how many times, and the line in its "still needs" list taken off."""
    out, count, in_list, left, at = [], 0, False, 0, None
    for line in text.splitlines(keepends=True):
        body, end = line.rstrip("\r\n"), line[len(line.rstrip("\r\n")):]
        if NEEDS_LIST.search(body):
            in_list, left, at = True, 0, None
        elif in_list and body.strip():
            m = BULLET.match(body)
            if not m:
                in_list = False
            else:
                inner = MARKER.fullmatch(m[1])
                if key(inner[1] if inner else m[1]) in wanted:
                    at = len(out) if at is None else at
                    ending = end
                    continue
                left += 1
        elif in_list and (left or at is not None):
            in_list = False
        if not in_list and at is not None:
            if not left:
                out.insert(at, "- Nothing else right now." + ending)
            at = None
        def put(m):
            nonlocal count
            if key(m[1]) not in wanted:
                return m[0]
            count += 1
            return answer
        out.append(MARKER.sub(put, body) + end)
    if at is not None and not left:
        out.append("- Nothing else right now." + ending)
    return "".join(out), count


def plan(root, a):
    """(id, manifest, {name: (before, after)}, what to tell the member). Reads only."""
    answer, is_link = check_answer(a.answer)
    wanted = {key(w) for w in [a.gap, *(a.also or [])] if key(w)}
    if not wanted:
        raise ValueError('Name the gap in the drafts\' own words, such as --for "A booking link". answer.py list shows them.')
    include = {str(i).replace("\\", "/") for i in a.include or []}
    run = read_run(root)
    if not run.get("approved"):
        raise ValueError("The foundation has not been reviewed yet. Show the member the review page first.")
    pending, tell, gaps = {}, {"change": {}, "held": {}, "similar": {}, "unmarked": []}, {}
    content = {w for k in wanted for w in k.split() if len(w) > 3}
    for step in drafted(run):
        done, whole = 0, True
        for name in outputs(step):
            try:
                if not name.lower().endswith((".md", ".txt")):
                    raise ValueError("it is not a text draft")
                before = place(root, name).read_bytes()
                text = before.decode("utf-8")
            except UnicodeDecodeError:
                tell["held"][name] = "it is not saved as plain UTF-8 text"
                whole = False
                continue
            except (OSError, ValueError) as why:
                tell["held"][name] = str(why)
                whole = False
                continue
            for m in MARKER.finditer(text):
                if key(m[1]) not in wanted and content & set(key(m[1]).split()):
                    tell["similar"].setdefault(m[1], set()).add(name)
            after, n = fill(text, wanted, answer)
            if not n:
                continue
            others = sorted({x.rstrip(".,;:!?)*_") for x in LINK.findall(text) if link_id(x) != link_id(answer)}) if is_link else []
            if others and name not in include:
                tell["held"][name] = "it already has a different link: " + ", ".join(others[:3])
                whole = False
                continue
            pending[name] = (before, after.encode("utf-8"))
            tell["change"][name] = n
            done += n
        listed = [g for g in step.get("gaps") or [] if key(g) in wanted]
        if done and whole and listed:
            gaps[str(step.get("slug"))] = listed
        elif listed and not done and whole:
            tell["unmarked"].append(", ".join(outputs(step)) or str(step.get("slug")))
    if not pending:
        raise ValueError("No draft has that gap marked in those words, so there is nothing to fill in."
                         + "".join(f"\n  HELD  {n}: {w}" for n, w in tell["held"].items())
                         + "".join(f'\n  SIMILAR  "{w}" in {len(f)} draft(s)' for w, f in tell["similar"].items()))
    if is_link and any(BOOKING.search(w) for w in wanted) and (root / BF).exists():
        try:
            before = place(root, BF).read_bytes()
            text = before.decode("utf-8")
            found = FIELD.findall(text)
            if len(found) == 1:
                had = found[0][1]
                if had in ("", "-", "\u2013", "\u2014"):
                    pending[BF] = (before, FIELD.sub(lambda m: m[1] + " " + answer, text).encode("utf-8"))
                elif link_id(answer) not in had.casefold():
                    tell["held"][BF] = f'it already says "{had[:120]}". Ask which is right, then change that line by hand'
        except (OSError, ValueError) as why:
            tell["held"][BF] = str(why)
    manifest = {"for": a.gap, "answer": answer, "gaps": gaps, "files": {n: [digest(x), digest(y)] for n, (x, y) in pending.items()}}
    return digest(as_bytes(manifest))[:12], manifest, pending, tell


def set_gaps(root, gaps, back):
    """Take the filled gap off each step's list, or put it back. Only that: anything else in the run stays as it is now."""
    run = read_run(root)
    for step in run["steps"]:
        mine = gaps.get(str(step.get("slug")))
        if mine:
            now = [g for g in step.get("gaps") or [] if g not in mine]
            step["gaps"] = now + mine if back else now
    replace(place(root, RUN), as_bytes(run))


def store(root, name=""):
    folder = root / SAVED
    if folder.is_symlink() or vault_blocked(folder, work=True):
        raise ValueError("The folder for the copies cannot be used: " + SAVED)
    return folder / name if name else folder


def cmd_list(root, a):
    seen = {}
    for step in drafted(read_run(root)):
        for name in outputs(step):
            try:
                text = place(root, name).read_bytes().decode("utf-8")
            except (OSError, ValueError):
                print(f"HELD  {name}: it could not be read")
                continue
            for m in MARKER.finditer(text):
                e = seen.setdefault(key(m[1]), {"words": [], "in": []})
                for box, v in (("words", m[1]), ("in", name)):
                    if v not in e[box]:
                        e[box].append(v)
    if not seen:
        print("No draft has a marked gap.")
    for e in sorted(seen.values(), key=lambda e: -len(e["in"])):
        print(f'{len(e["in"])} draft{"" if len(e["in"]) == 1 else "s"}: {" / ".join(e["words"])}  ({", ".join(Path(n).name for n in e["in"])})')


def cmd_preview(root, a):
    token, manifest, pending, tell = plan(root, a)
    print(f'ANSWER  {manifest["answer"]}')
    for n, c in tell["change"].items():
        print(f'CHANGE  {n}: {c} place{"" if c == 1 else "s"}')
    if BF in pending:
        print(f"CHANGE  {BF}: fills in the blank line for how someone books")
    for n, why in tell["held"].items():
        print(f"HELD  {n}: {why}")
    for w, files in tell["similar"].items():
        print(f'SIMILAR  "{w}" in {len(files)} draft(s), left alone. If the member says it is the same thing, add --also "{w}"')
    for n in tell["unmarked"]:
        print(f"LOOK  {n}: its list asks for this, but no gap is marked in the text. Read it and place it by hand")
    print(f"ID  {token}")
    print("NEXT  Nothing has changed yet. Show the member this list. On their yes, run apply with the same words and --approve " + token)


def cmd_apply(root, a):
    token, manifest, pending, tell = plan(root, a)
    if a.approve != token:
        raise ValueError("This is not what the member said yes to: a draft or the answer changed since the preview. Show a new preview and ask again.")
    folder = store(root, token)
    if folder.exists():
        folder = store(root, token + "-" + datetime.now().strftime("%H%M%S%f"))
    folder.mkdir(parents=True)
    for i, (before, _) in enumerate(pending.values()):
        (folder / str(i)).write_bytes(before)
    (folder / "manifest.json").write_bytes(as_bytes({**manifest, "at": datetime.now().isoformat()}))
    if BF in pending:  # the protocol's own copy, before the first change of the day
        copy = root / "backups" / f"BUILDROOM_BUSINESS_FILE-{date.today().isoformat()}.md"
        if not copy.exists():
            copy.parent.mkdir(exist_ok=True)
            copy.write_bytes(pending[BF][0])
    written = []
    try:
        for name, (before, after) in pending.items():
            path = place(root, name)
            if path.read_bytes() != before:
                raise ValueError(name + " changed a moment ago. Nothing was kept. Show a new preview.")
            replace(path, after)
            written.append(name)
        set_gaps(root, manifest["gaps"], back=False)
    except Exception:
        for name in written:
            if place(root, name).read_bytes() == pending[name][1]:
                replace(place(root, name), pending[name][0])
        shutil.rmtree(folder, ignore_errors=True)
        raise
    print(f"DONE  {len(tell['change'])} draft{'' if len(tell['change']) == 1 else 's'} filled in" + (", and the booking line in the Business File" if BF in pending else ""))
    for n, why in tell["held"].items():
        print(f"HELD  {n}: {why}")
    print("NEXT  Run drafts.py check, then build the report and Your Build again. Nothing is live. To take it back: answer.py undo")


def cmd_undo(root, a):
    base = store(root)
    made = sorted((p for p in base.glob("*/manifest.json") if not p.parent.name.endswith("-undone")), key=lambda p: json.loads(p.read_bytes())["at"]) if base.is_dir() else []
    if not made:
        raise ValueError("There is nothing to undo.")
    folder = made[-1].parent
    m = json.loads(made[-1].read_bytes())
    back, kept = [], []
    for i, (name, (before, after)) in enumerate(m["files"].items()):
        original = (folder / str(i)).read_bytes()
        try:
            path = place(root, name)
            now = digest(path.read_bytes())
        except (OSError, ValueError) as why:
            kept.append(f"{name}: {why}")
            continue
        if digest(original) != before:
            kept.append(f"{name}: the saved copy was changed, so it was not used")
        elif now == after:
            replace(path, original)
            back.append(name)
        elif now != before:
            kept.append(f"{name}: someone edited it since, so it keeps the edit. Take the answer out by hand if it is wrong")
    try:
        slugs = {str(s.get("slug")) for s in read_run(root)["steps"] if isinstance(s, dict) and set(outputs(s)) & set(back)}
        set_gaps(root, {s: g for s, g in m["gaps"].items() if s in slugs}, back=True)
    except (OSError, ValueError) as why:
        kept.append(f"{RUN}: its list of gaps was left alone ({why})")
    folder.rename(folder.with_name(folder.name + datetime.now().strftime("-%Y%m%d%H%M%S%f") + "-undone"))
    print(f"UNDONE  {len(back)} file{'' if len(back) == 1 else 's'} put back as they were")
    for k in kept:
        print("KEPT  " + k)
    print("NEXT  Build the report and Your Build again, so they match")


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("action", choices=("list", "preview", "apply", "undo"))
    ap.add_argument("--for", dest="gap", default="", help="the gap, in the drafts' own words")
    ap.add_argument("--answer", help="the member's answer")
    ap.add_argument("--answer-file", type=Path, help="the same, from a file")
    ap.add_argument("--also", nargs="*", help="other wordings the member says mean the same")
    ap.add_argument("--include", nargs="*", help="held drafts the member has looked at and wants filled in too")
    ap.add_argument("--approve", help="the ID of the preview the member said yes to")
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="the folder that holds the Business File")
    a = ap.parse_args()
    if a.answer_file:
        a.answer = a.answer_file.read_text(encoding="utf-8-sig")
    {"list": cmd_list, "preview": cmd_preview, "apply": cmd_apply, "undo": cmd_undo}[a.action](a.root.resolve(strict=True), a)


if __name__ == "__main__":
    try:
        main()
    except json.JSONDecodeError:
        sys.exit("STOPPED  autopilot/run.json is damaged, so nothing was changed.")
    except (OSError, ValueError, KeyError) as why:
        sys.exit(f"STOPPED  {why}")
