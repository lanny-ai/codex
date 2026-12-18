#!/usr/bin/env python3
"""Preview a booking link across existing Autopilot drafts. No network or publishing."""
import argparse
import hashlib
import json
import os
from pathlib import Path

# BEGIN vault policy
"""Embedded in standalone helpers by sync-vault.py. Keep these functions dependency-free."""
import re
from pathlib import Path

SETTING = re.compile(r"^\s*(?:[-*]\s*)?\**\s*(sessions may read my notes|never read|session notes)\s*\**\s*:\s*\**\s*(.*?)\s*$", re.I)


def settings(root):
    out = {"read": "ask", "never": [], "notes": None}
    rules = root / "VAULT.md"
    closed = {"read": "never", "never": [], "notes": "off"}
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
    """Recheck ancestors on reuse, including when the chosen source is a subfolder."""
    import os
    p = Path(os.path.abspath(path))
    for parent in reversed([p, *p.parents]):
        if parent.is_symlink():
            return True
        if not parent.is_dir():
            continue
        rule = parent / "VAULT.md"
        if not rule.exists() and not rule.is_symlink():
            continue
        policy = settings(parent)
        if not work and ((writing and policy["notes"] == "off") or (not writing and policy["read"] == "never")):
            return True
        rel = p.relative_to(parent).as_posix().casefold()
        for item in policy["never"]:
            name = item.casefold()
            if name in rel.split("/") or rel == name or rel.startswith(name + "/"):
                return True
    return p.is_file() and p.stat().st_nlink > 1
# END vault policy
import re
import tempfile
from urllib.parse import urlsplit

RUN = "autopilot/run.json"
BF = "BUILDROOM_BUSINESS_FILE.md"
FIELD = "- **How someone books or buys (link if there is one):**"
GAP = r"(?:(?:a|your|the) )?booking (?:link|url)|(?:un |el )?enlace de reserva"
MARKER = re.compile(r"\[needs you:\s*(?:" + GAP + r")\.?\s*\]", re.I)
DIGEST = re.compile("[0-9a-f]{64}")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode()


def safe(root, name):
    p = Path(name)
    if name not in (RUN, BF) and not (p.parent == Path("autopilot/drafts") and p.suffix == ".md"):
        raise ValueError("Only flat Autopilot Markdown drafts are supported.")
    for part in p.parts:
        root = root / part
        if root.is_symlink():
            raise ValueError("Linked paths cannot be edited.")
    if vault_blocked(root, work=True):
        raise ValueError("This path is off limits.")
    if not root.is_file() or root.stat().st_nlink != 1:
        raise ValueError("Missing or linked file: " + name)
    return root


def changes(root, url):
    u = urlsplit(url)
    if (u.scheme != "https" or not u.hostname or "." not in u.hostname or u.username is not None
            or not re.fullmatch(r"https://[A-Za-z0-9._~%:/?&=+#-]+",url)
            or "/mcp/" in url.lower() or re.search(r"(?i)[?&](token|key|secret|password)=",url)):
        raise ValueError("Use a public HTTPS booking URL without credentials.")
    original = safe(root, RUN).read_bytes()
    run = json.loads(original)
    if not run.get("approved"):
        raise ValueError("The foundation needs approval first.")
    pending, held = {}, []
    for step in run["steps"]:
        if step.get("status") not in ("drafted", "partial"):
            continue
        touched, complete = False, True
        for name in step.get("outputs", []):
            try:
                before = safe(root, name).read_bytes()
                body = before.decode("utf8")
            except (OSError, ValueError):
                held.append(name)
                complete = False
                continue
            if not MARKER.search(body):
                continue
            # A second destination may be an intentional override. Never replace it.
            if any(x.rstrip(".,") != url for x in re.findall(r"https?://[^\s<>)\]]+", body)):
                held.append(name)
                complete = False
                continue
            pending[name] = (before, MARKER.sub(url, body).encode())
            touched = True
        if touched and complete:
            step["gaps"] = [g for g in step.get("gaps",[]) if not re.fullmatch(GAP, g.strip().rstrip("."), re.I)]
    if not pending:
        raise ValueError("No unambiguous booking markers. Review the drafts by hand.")
    if (root / BF).exists():
        before = safe(root, BF).read_bytes()
        txt = before.decode("utf8")
        field = re.compile("^" + re.escape(FIELD) + r"[ \t]*(?:—|-)?[ \t]*(?=\r?$)", re.M)
        if len(field.findall(txt)) == 1 and txt.count(FIELD) == 1:
            pending[BF] = (before, field.sub(FIELD+" "+url,txt).encode())
        elif FIELD+" "+url not in txt:
            raise ValueError("Confirm the existing booking details in the Business File first.")
    pending[RUN] = (original, encode(run))
    manifest = {"url": url, "held": held, "files": {k:[digest(x),digest(y)] for k,(x,y) in pending.items()}}
    return digest(encode(manifest)), manifest, pending


def replace(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(content)
    try:
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def backup(root, token):
    if not DIGEST.fullmatch(token):
        raise ValueError("Use the exact preview ID.")
    folder = root / "autopilot" / "answer-backups"
    if vault_blocked(folder / token, work=True) or folder.is_symlink() or (folder / token).is_symlink() or (root/"autopilot").is_symlink():
        raise ValueError("Refusing linked backup.")
    return folder / token


def apply(root, url, approve):
    token, manifest, pending = changes(root,url)
    if approve != token:
        raise ValueError("The preview changed. Review it and approve again.")
    folder = backup(root,token)
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    for i,(before,_) in enumerate(pending.values()):
        (folder / str(i)).write_bytes(before)
    (folder / "manifest.json").write_bytes(encode(manifest))
    written = []
    try:
        for name,(before,after) in pending.items():
            path = safe(root,name)
            if path.read_bytes() != before:
                raise ValueError("A file changed while applying. Review again.")
            replace(path,after)
            written.append(name)
    except Exception:
        for name in reversed(written):
            path = safe(root,name)
            if path.read_bytes() == pending[name][1]:
                replace(path,pending[name][0])
        raise
    return {"changed": written, "held": manifest["held"], "undo": token}


def undo(root, token):
    folder = backup(root,token)
    data = (folder / "manifest.json").read_bytes()
    if digest(data) != token:
        raise ValueError("Backup manifest has changed.")
    restore = {}
    for i,(name,(before,after)) in enumerate(json.loads(data)["files"].items()):
        path = safe(root,name)
        original = (folder / str(i)).read_bytes()
        if digest(original) != before or digest(path.read_bytes()) not in (before, after):
            raise ValueError("A draft or backup changed. Keep the newer edits and reconcile manually.")
        restore[path] = original
    for path,content in restore.items():
        replace(path,content)
    # Retain recovery history while permitting the same preview after an undo.
    folder.rename(Path(tempfile.mkdtemp(dir=folder.parent)) / "restored")
    return {"restored": len(restore)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action", choices=["preview","apply","undo"])
    ap.add_argument("--url")
    ap.add_argument("--approve", help="Exact preview ID, only after the member approves")
    a = ap.parse_args()
    root = Path.cwd()
    if a.action == "undo":
        result = undo(root,a.approve or "")
    elif a.action == "apply":
        result = apply(root,a.url or "",a.approve)
    else:
        token, manifest, pending = changes(root,a.url or "")
        result = {"preview":token, "booking":a.url, "held":manifest["held"],
                  "changes":{k:("update gap list" if k==RUN else "fill blank booking field" if k==BF
                                else len(MARKER.findall(x.decode()))) for k,(x,_) in pending.items()}}
    print(json.dumps(result,indent=2,ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as exc:
        raise SystemExit(f"Stopped. {exc}")
