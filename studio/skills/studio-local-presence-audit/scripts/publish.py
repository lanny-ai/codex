#!/usr/bin/env python3
"""Publish the audit pages to the builder's own Cloudflare Pages project.

  publish.py Audits/_site --project my-pages            uploads the whole folder; every dossier keeps its private address
  publish.py Audits/_site --project my-pages --dry-run  shows what would be uploaded and changes nothing
  publish.py Audits/_site --project my-pages --domain audits.example.com
                                                        after a good upload, writes each page's full address into its
                                                        audit (published_url), which puts the QR code on the printed sheet

It runs Cloudflare's own command-line tool (wrangler) through npx, so Node.js must be on the computer. The token comes
from CLOUDFLARE_API_TOKEN and CLOUDFLARE_ACCOUNT_ID, in the environment or a .env file (the Key Ring writes them:
key_ring.py add cloudflare). The token is never a command-line argument and is never printed.

Each upload replaces the project's pages with this folder, which is why every audit lives in the one _site folder.
Use a Pages project kept for audits; do not point this at a project that serves anything else.

Not yet proven: this wrapper has been tested with a stand-in for wrangler, not against a real Cloudflare account.
Standard library only.
"""
import argparse, json, os, re, shutil, subprocess, sys
from pathlib import Path


def read_env(path):
    out = {}
    p = Path(path)
    if p.is_file():
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", line)
            if m and not line.lstrip().startswith("#"):
                out[m.group(1)] = m.group(2).strip().strip("'\"")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--project", required=True, help="the name of the Cloudflare Pages project kept for audits")
    ap.add_argument("--env", default=".env")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--domain", help="the domain the Pages project answers on, for example audits.example.com")
    a = ap.parse_args()
    folder = Path(a.folder)
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,57}", a.project):
        sys.exit("A Pages project name is lower-case letters, digits and hyphens.")
    if a.domain and not re.fullmatch(r"[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+", a.domain):
        sys.exit("--domain is a bare domain name such as audits.example.com, with no https:// and no path.")
    pages = sorted(str(p.relative_to(folder)) for p in folder.rglob("index.html")) if folder.is_dir() else []
    if not pages:
        sys.exit(f"No pages found in {folder}. Make one first with: audit.py dossier Audits/SLUG/audit.json")
    if any(p.name == "worksheet.html" for p in folder.rglob("*.html")):
        sys.exit("A builder worksheet is inside the folder to publish. Worksheets are private: move it out and run this again.")
    if not (folder / "_headers").is_file():
        sys.exit("The folder has no _headers file, so search engines would not be told to stay away. Run audit.py dossier again; it writes one.")
    if a.dry_run:
        return print(json.dumps({"would_publish": pages, "project": a.project, "note": "Nothing was uploaded."}, indent=1))
    env = read_env(a.env)
    token = os.environ.get("CLOUDFLARE_API_TOKEN") or env.get("CLOUDFLARE_API_TOKEN")
    account = os.environ.get("CLOUDFLARE_ACCOUNT_ID") or env.get("CLOUDFLARE_ACCOUNT_ID")
    if not token or not account:
        return print(json.dumps({"published": False, "why": "no_key", "next": "Offer the Key Ring once: \"Add my Cloudflare key\". Until then, send the page as a file."}))
    npx = shutil.which("npx")
    if not npx:
        return print(json.dumps({"published": False, "why": "no_node", "next": "Node.js is not on this computer, so Cloudflare's tool cannot run. Send the page as a file, or install Node.js from nodejs.org."}))
    r = subprocess.run([npx, "--yes", "wrangler", "pages", "deploy", str(folder), "--project-name", a.project, "--branch", "main", "--commit-dirty=true"],
                       capture_output=True, text=True, timeout=600, stdin=subprocess.DEVNULL,
                       env={**os.environ, "CLOUDFLARE_API_TOKEN": token, "CLOUDFLARE_ACCOUNT_ID": account})
    out = (r.stdout + "\n" + r.stderr).replace(token, "***")
    urls = re.findall(r"https://[a-z0-9.-]+\.pages\.dev\S*", out)
    if r.returncode != 0:
        return print(json.dumps({"published": False, "why": "refused", "detail": out.strip()[-600:],
                                 "next": "Read the detail to the builder in plain words. A common cause is a project name that does not exist yet in their Cloudflare account."}, indent=1))
    recorded = []
    if a.domain:
        for f in sorted(folder.parent.glob("*/audit.json")):
            try:
                au = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            addr = str(au.get("address") or "")
            if addr and (folder / addr / "index.html").is_file():
                au["published_url"] = f"https://{a.domain}/{addr}/"
                f.write_text(json.dumps(au, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
                recorded.append({"audit": str(f), "address": au["published_url"]})
    print(json.dumps({"published": True, "pages": pages, "cloudflare_address": urls[-1] if urls else None, "recorded": recorded,
                      "note": "Each dossier is at the project's address, or the builder's own domain if one is connected, followed by its private path. Open one to confirm before sending the link."}, indent=1))


if __name__ == "__main__":
    main()
