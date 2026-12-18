"""Subscription workspace and isolated demo. Run on a private, authenticated Cloud portal only."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
import json
import re
import threading

import library
import subscription
from landscape import landscape
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CONNECTOR = ROOT / "connector"
sys.path.insert(0, str(ROOT / "tests/v2"))
sys.path.insert(0, str(CONNECTOR))
import join
import pilot

BANNER = """<div id="sandbox-bar" style="background:#10263c;color:#fff;display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;padding:12px max(5%,16px);font:600 14px/1.5 system-ui">
<a style="color:#ffdc91;text-decoration:none" href="/">← Build Room OS 2.0</a>
<span id="sandbox-note">Reference &amp; demo · Use the workspace for real sessions</span></div>
<script>if ((new URLSearchParams(location.search).get("lang")||navigator.language).startsWith("es"))
document.getElementById("sandbox-note").textContent="Guía y ejemplo · Vuelve al inicio para trabajar";</script>"""


def sample_join():
    # Run the real pending/approved UI without submitting a form or issuing a key.
    page = join.JOIN_PAGE
    start = page.index('  const r=await fetch("/join"')
    end = page.index("  out.textContent=(es?",start)
    page = page[:start] + '''  const j=waiting?{state:"approved",key:"TEST-ONLY",message:"Sample link ready. No account was created."}:
    {state:"pending",message:"Simulated approval pending. Select Check again to continue."};
  waiting=true;
''' + page[end:]
    page = page.replace('let key="",busy=false;', '''let key="",busy=false,waiting=false;
for(const [id,value] of Object.entries({name:"Sam Example",email:"sam@example.org",code:"DEMO"})){
  $(id).value=value; $(id).readOnly=true; $(id).autocomplete="off";
}''')
    return page


def walkthrough():
    # Generate the same proposed edits as the CLI without exposing a write endpoint.
    with TemporaryDirectory(dir=HERE) as tmp:
        root = Path(tmp) / "demo"
        pilot.create(root)
        page = (root / "START-HERE.html").read_text(encoding="utf8")
    page = page.replace("OFFLINE WALKTHROUGH","MEMBER WALKTHROUGH").replace(
        "Refresh to start over.","This browser remembers the step.").replace(
        "function show(i){", """function show(i){
 try{localStorage.setItem('room-test-step', String(i))}catch{}""").replace(
        "show(0);", """let saved=0;
try { saved=Number(localStorage.getItem('room-test-step')) } catch {}
show(Number.isInteger(saved) && stages[saved] ? saved : 0);""")
    return page.replace("<main>", "<body><main>",1)


def pages():
    routes = {"/demo": (HERE / "demo.html").read_text(encoding="utf8"), "/join":sample_join(),
              "/walkthrough":walkthrough(), "/viewer":(ROOT / "rollout/Business_File_Viewer.html").read_text(encoding="utf8")}
    for name in ("guide","start","skydive","example-build","example-onepage","example-review",
                 "example-referrals","example-sales-script","example-offer-page"):
        html = (CONNECTOR / (name+".html")).read_text(encoding="utf8")
        html = re.sub(r"<!--video-->.*?<!--/video-->", "", html, flags=re.S)
        routes["/"+name.replace("example-","example/")] = html
    for key,html in routes.items():
        if key == "/walkthrough":
            html = html.replace("<body>","<body>"+BANNER.replace('href="/"','href="/demo"'),1)
        elif key == "/guide":
            html = html.replace("<body>","<body>"+BANNER,1).replace('${sayBtn(cmd)}', '${sayBtn(cmd)}<a style="font-weight:700;color:#126053" href="/#tool/${t[1]}">${LANG==="es"?"Abrir herramienta":"Open tool"} →</a>',1)
        else:
            html = re.sub(r"<body[^>]*>",lambda m:m.group()+BANNER,html,count=1,flags=re.I)
        html = html.replace("guide.aimomentumlabs.com","preview.invalid").replace("location.origin",'"https://preview.invalid"')
        routes[key] = html.encode("utf8")
    routes.update({"/": (HERE/"home.html").read_bytes(), "/room.css":(HERE/"room.css").read_bytes(),
                   "/room.js":(HERE/"room.js").read_bytes(),"/landscape.svg":landscape(),
                   "/tools.json":json.dumps(list(library.TOOLS.values())).encode(),
                   "/workspace.zip":library.workspace_zip()})
    for slug in library.TOOLS:
        routes["/pack/"+slug] = library.instructions(slug).encode()
    return routes


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never log paths or queries.

    def do_POST(self):
        if self.path!="/session":
            self.send_error(405)
            return
        if (self.headers.get("X-Build-Room")!="private-v1" or
            self.headers.get("Sec-Fetch-Site","same-origin")!="same-origin" or
            self.headers.get_content_type()!="application/json"):
            self.send_error(403)
            return
        try:
            count = int(self.headers.get("Content-Length", "0"))
            if not 0<count<=450000:
                raise ValueError
            payload = subscription.request(json.loads(self.rfile.read(count)))
            code=200
        except (ValueError,RecursionError,subscription.Problem) as exc:
            code=400
            payload={"error":str(exc) if isinstance(exc,subscription.Problem) else "Invalid request."}
        body=json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type","application/json")
        self.send_header("Cache-Control","private, no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path=urlsplit(self.path).path
        page = self.server.pages.get(path)
        self.send_response(200 if page else 404)
        if not page:
            page = b'<p>This route is disabled in the private test. <a href="/">Return to the workspace</a></p>'
        kind={"/room.js":"text/javascript","/room.css":"text/css","/landscape.svg":"image/svg+xml",
              "/tools.json":"application/json","/workspace.zip":"application/zip"}.get(path,"text/html; charset=utf-8")
        if page and path.startswith("/pack/") and path[6:] in library.TOOLS:
            kind="text/plain; charset=utf-8"
            self.send_header("Content-Disposition",f'attachment; filename="BuildRoom-{path[6:]}.txt"')
        if path=="/workspace.zip":
            self.send_header("Content-Disposition",'attachment; filename="Build-Room-Private.zip"')
        self.send_header("Content-Type",kind)
        self.send_header("Cache-Control","private, no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Robots-Tag","noindex, nofollow, noarchive")
        self.send_header("Referrer-Policy","no-referrer")
        if path=="/":
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; "
                             "connect-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
        else:
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                         "img-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'")
        self.send_header("Content-Length",str(len(page)))
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(page)

    do_HEAD = do_GET


if __name__ == "__main__":
    site = pages()
    threading.Thread(target=subscription.cleanup_loop,daemon=True).start()
    with ThreadingHTTPServer(("0.0.0.0",3000),Handler) as server:
        server.pages = site
        server.serve_forever()
