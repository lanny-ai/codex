"""Read-only owner preview. Run on a private, authenticated Cloud portal only."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
import re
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
<span id="sandbox-note">Private test · Fictional data only · No live connections</span></div>
<script>if ((new URLSearchParams(location.search).get("lang")||navigator.language).startsWith("es"))
document.getElementById("sandbox-note").textContent="Prueba privada · Solo datos ficticios · Sin conexiones reales";</script>"""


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
    routes = {"/": (HERE / "home.html").read_text(encoding="utf8"), "/join":sample_join(),
              "/walkthrough":walkthrough(), "/viewer":(ROOT / "rollout/Business_File_Viewer.html").read_text(encoding="utf8")}
    for name in ("guide","start","skydive","example-build","example-onepage","example-review",
                 "example-referrals","example-sales-script","example-offer-page"):
        html = (CONNECTOR / (name+".html")).read_text(encoding="utf8")
        html = re.sub(r"<!--video-->.*?<!--/video-->", "", html, flags=re.S)
        routes["/"+name.replace("example-","example/")] = html
    for key,html in routes.items():
        if key != "/":
            html = re.sub(r"<body[^>]*>",lambda m:m.group()+BANNER,html,count=1,flags=re.I)
        html = html.replace("guide.aimomentumlabs.com","preview.invalid").replace("location.origin",'"https://preview.invalid"')
        routes[key] = html.encode("utf8")
    return routes


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Never log paths or queries.

    def do_GET(self):
        page = self.server.pages.get(urlsplit(self.path).path)
        self.send_response(200 if page else 404)
        if not page:
            page = b'<p>This route is disabled in the private test. <a href="/">Return to the workspace</a></p>'
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Cache-Control","private, no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Robots-Tag","noindex, nofollow, noarchive")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                         "img-src data:; connect-src 'none'; form-action 'none'; base-uri 'none'")
        self.send_header("Content-Length",str(len(page)))
        self.end_headers()
        if self.command == "GET":
            self.wfile.write(page)

    do_HEAD = do_GET


if __name__ == "__main__":
    site = pages()
    with ThreadingHTTPServer(("0.0.0.0",3000),Handler) as server:
        server.pages = site
        server.serve_forever()
