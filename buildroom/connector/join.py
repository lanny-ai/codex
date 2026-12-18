"""Build Room connector: self-serve sign-up with instant access for clear payers and admin approval for the rest.

    /join   the member page: name, email and the room code announced at the live session
    /admin  the owner page: pending requests, approve or decline, a link to send by hand

Settings (host variables):
    BUILDROOM_DATA_DIR            folder that survives restarts (a Railway volume), holds signups.json
    BUILDROOM_JOIN_CODE           the room code; sign-up is closed when it is not set
    BUILDROOM_JOIN_UNTIL          last day sign-up is open (YYYY-MM-DD, UTC); closed after it
    BUILDROOM_PREAPPROVED         JSON list of sha256(lowercase email) for instant access; no emails are stored
    BUILDROOM_ADMIN_KEY_SHA256    sha256 of the owner's admin key
Standard library only.
"""
import hashlib, hmac, json, os, re, secrets, threading, time
from datetime import date, datetime, timezone
from pathlib import Path

EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,24}$")


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def norm_email(e):
    return (e or "").strip().lower()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    """signups.json: members created by sign-up (key fingerprints only) and access requests."""

    def __init__(self, data_dir):
        self.path = Path(data_dir) / "signups.json" if data_dir else None
        self.lock = threading.Lock()
        self._mem = {"members": [], "requests": []}

    def load(self):
        if not self.path:
            return self._mem
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"members": [], "requests": []}

    def save(self, data):
        if not self.path:
            self._mem = data
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    def members(self):
        return list(self.load().get("members", []))

    def issue_key(self, email, name, via):
        """Create the member, or give an existing sign-up member a new key (the old one stops)."""
        key = "br_" + secrets.token_urlsafe(24)
        with self.lock:
            d = self.load()
            m = next((x for x in d["members"] if x["email"] == email), None)
            if m:
                m["key_sha256"], m["status"], m["rotated"] = sha(key), "active", now()
            else:
                d["members"].append({"email": email, "name": name, "key_sha256": sha(key), "status": "active",
                                     "current_until": None, "added": date.today().isoformat(), "via": via})
            self.save(d)
        return key

    def request(self, email, name):
        with self.lock:
            d = self.load()
            r = next((x for x in d["requests"] if x["email"] == email), None)
            if not r:
                r = {"email": email, "name": name, "at": now(), "status": "pending"}
                d["requests"].append(r)
                self.save(d)
            return dict(r)

    def decide(self, email, decision):
        with self.lock:
            d = self.load()
            r = next((x for x in d["requests"] if x["email"] == email), None)
            if decision in ("approve", "decline"):
                if not r:
                    return None
                r["status"], r["decided"] = ("approved" if decision == "approve" else "declined"), now()
            elif decision == "lapse":
                m = next((x for x in d["members"] if x["email"] == email), None)
                if not m:
                    return None
                m["status"] = "lapsed"
            self.save(d)
            return True


class Join:
    def __init__(self, store, existing_emails):
        self.store = store
        self.existing_emails = existing_emails  # callable: emails already on the host's member list
        self.hits = {}

    # -- settings, read each time so a host change applies at once
    def code(self):
        return os.environ.get("BUILDROOM_JOIN_CODE", "").strip()

    def open_now(self):
        if not self.code():
            return False
        until = os.environ.get("BUILDROOM_JOIN_UNTIL", "").strip()
        return not until or datetime.now(timezone.utc).date() <= date.fromisoformat(until)

    def preapproved(self, email):
        try:
            return sha(email) in set(json.loads(os.environ.get("BUILDROOM_PREAPPROVED", "[]")))
        except ValueError:
            return False

    def admin_ok(self, key):
        want = os.environ.get("BUILDROOM_ADMIN_KEY_SHA256", "")
        return bool(want and key) and hmac.compare_digest(sha(key), want)

    def limited(self, ip, limit=30, window=600):
        t = time.time()
        q = [x for x in self.hits.get(ip, []) if t - x < window]
        q.append(t)
        self.hits[ip] = q
        return len(q) > limit

    def submit(self, ip, body):
        """Returns (http_status, json)."""
        if self.limited(ip):
            return 429, {"state": "slow_down", "message": "Too many tries. Wait ten minutes and try again."}
        if not self.open_now():
            return 403, {"state": "closed", "message": "Sign-up is closed. Ask the Build Room team for your link."}
        name = (body.get("name") or "").strip()[:80]
        email = norm_email(body.get("email"))
        code = (body.get("code") or "").strip().upper()
        if not hmac.compare_digest(code, self.code().upper()):
            return 400, {"state": "bad_code", "message": "That room code is not right. Check it with the host and try again."}
        if not EMAIL.match(email):
            return 400, {"state": "bad_email", "message": "Please enter the email you use for the Build Room."}
        if email in self.existing_emails():
            return 200, {"state": "already", "message": "You already have a personal link from the Build Room team. Use that one, or ask the team for a new one."}
        mine = next((m for m in self.store.members() if m["email"] == email), None)
        if mine and mine.get("status") != "active":
            # access the team stopped does not come back by signing up again
            return 200, {"state": "declined", "message": "Your Build Room access is not current. Please contact the Build Room team."}
        if mine and body.get("replace") is not True:
            # A link is shown once and only its fingerprint is kept, so it cannot be shown again. Making a new
            # one stops the old one, which may already be set up in Claude: ask before doing that.
            return 200, {"state": "have_link", "message": "You already have a Build Room OS link, and it is still working. "
                         "If you set it up in Claude, you do not need to do anything. A new link will switch your old one off, "
                         "and you would have to add the new one to Claude again."}
        if mine or self.preapproved(email):
            return 200, {"state": "approved", "key": self.store.issue_key(email, name, "instant"),
                         "message": "Here is your new personal link. Your old one no longer works." if mine else "You're in. Here is your personal link."}
        r = self.store.request(email, name)
        if r["status"] == "approved":
            return 200, {"state": "approved", "key": self.store.issue_key(email, name, "approved"),
                         "message": "You're approved. Here is your personal link."}
        if r["status"] == "declined":
            return 200, {"state": "declined", "message": "We couldn't match this email to a current membership. Please contact the Build Room team."}
        return 200, {"state": "pending", "message": "Thanks. The Build Room team will check your membership. Come back to this page in a little while and enter the same email to get your link."}

    def admin(self, method, path, key, body):
        if not self.admin_ok(key):
            return 401, {"error": "Admin key required."}
        if method == "GET":
            d = self.store.load()
            return 200, {"open": self.open_now(), "until": os.environ.get("BUILDROOM_JOIN_UNTIL"),
                         "requests": d.get("requests", []),
                         "members": [{k: m.get(k) for k in ("email", "name", "status", "added", "via")} for m in d.get("members", [])]}
        email, decision = norm_email(body.get("email")), body.get("decision")
        if decision == "link":
            name = next((r["name"] for r in self.store.load().get("requests", []) if r["email"] == email), "")
            self.store.decide(email, "approve")
            return 200, {"key": self.store.issue_key(email, name, "admin")}
        if decision not in ("approve", "decline", "lapse") or not self.store.decide(email, decision):
            return 400, {"error": "Nothing to change for that email."}
        return 200, {"ok": True}


STYLE = """<style>
:root{--bg:#f7f5f0;--card:#fff;--ink:#16202c;--soft:#4a5563;--line:#d9d4c7;--accent:#c2410c;--ok:#166534;--okbg:#e8f5ec;--wait:#854d0e;--waitbg:#fdf3dc}
@media (prefers-color-scheme:dark){:root{--bg:#14181f;--card:#1d232c;--ink:#eef0f3;--soft:#b8c0cc;--line:#333b47;--accent:#fb923c;--ok:#86efac;--okbg:#173322;--wait:#fcd34d;--waitbg:#3a2f12}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:19px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:640px;margin:0 auto;padding:28px 16px 60px}h1{font-size:30px;line-height:1.2;margin:0 0 6px}p.lede{color:var(--soft);margin:0 0 22px}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:22px;margin:0 0 18px}
label{display:block;font-weight:600;margin:14px 0 6px}input{width:100%;font:inherit;padding:12px 14px;border:2px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink)}
input:focus{outline:3px solid var(--accent);outline-offset:1px}
button{font:inherit;font-weight:700;padding:13px 20px;border-radius:10px;border:0;background:var(--accent);color:#fff;cursor:pointer;margin-top:18px;min-height:48px}
button.ghost{background:transparent;color:var(--ink);border:2px solid var(--line);margin:4px 6px 0 0;padding:8px 14px;min-height:40px;font-size:16px}
.ok{background:var(--okbg);color:var(--ok)}.wait{background:var(--waitbg);color:var(--wait)}.msg{border-radius:10px;padding:14px 16px;margin-top:16px;font-weight:600}
.link{word-break:break-all;font:16px/1.4 ui-monospace,Menlo,monospace;background:var(--bg);border:1px solid var(--line);border-radius:10px;padding:12px;margin:10px 0}
ol li{margin:6px 0}table{width:100%;border-collapse:collapse;font-size:16px}td,th{border-bottom:1px solid var(--line);padding:8px 6px;text-align:left;vertical-align:top}
.small{font-size:15px;color:var(--soft)}
</style>"""

JOIN_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Build Room OS: get your link</title>""" + STYLE + """</head><body><main>
<h1>Get your Build Room OS link</h1>
<p class="lede">One private link connects your app to every Build Room session.</p>
<div class="card" id="formcard"><form id="f">
<label for="app">Choose your app</label><select id="app" style="font:inherit;padding:10px">
<option value="claude">Claude</option><option value="cc">Claude Code</option><option value="codex">Codex</option></select>
<label for="name">Your name</label><input id="name" autocomplete="name" required>
<label for="email">Your Build Room email</label><input id="email" type="email" autocomplete="email" required>
<label for="code">Room code (from the host)</label><input id="code" autocapitalize="characters" required>
<button type="submit" id="submit">Get my link</button></form><div id="out" role="status" aria-live="polite"></div></div>
<div class="card" id="steps" hidden><h2>Your personal link</h2>
<p id="warning">Keep it private. Never paste it into chat or share a screenshot of this page.</p>
<div class="link" id="link" tabindex="0"></div><button class="ghost" id="copy" type="button">Copy link</button>
<p id="how"></p><a id="next" href="/start#s2">Show setup instructions</a>
</div>
<script>
const $=id=>document.getElementById(id);
const params=new URLSearchParams(location.search);
const es=(params.get("lang")||navigator.language).startsWith("es");
const say=(en,spanish)=>es?spanish:en;
if(["claude","cc","codex"].includes(params.get("app"))) $("app").value=params.get("app");
if(es){
 document.documentElement.lang="es";
 document.title=document.querySelector("h1").textContent="Obtén tu enlace de Build Room OS";
 document.querySelector(".lede").textContent="Un enlace privado conecta tu aplicación a todas las sesiones.";
 document.querySelectorAll("label").forEach((l,i)=>l.textContent=["Elige tu aplicación","Tu nombre","Tu correo de Build Room","Código de la sala"][i]);
 $("submit").textContent="Obtener mi enlace";
 document.querySelector("h2").textContent="Tu enlace personal";
 $("warning").textContent="Es privado. No lo pegues en el chat ni compartas una captura de esta página.";
 $("next").textContent="Ver instrucciones de configuración";
}
const messages={pending:"Estamos revisando tu membresía. Vuelve a consultar en unos minutos.",
 approved:"Tu enlace está listo.",bad_code:"Comprueba el código con tu anfitrión.",bad_email:"Usa tu correo de Build Room.",
 already:"Ya tienes un enlace. Usa el que te dio el equipo o pide otro.",closed:"El registro está cerrado. Pide tu enlace al equipo.",
 declined:"Consulta tu membresía con el equipo.",slow_down:"Espera diez minutos antes de volver a intentarlo.",
 have_link:"Ya tienes un enlace activo. Si pides otro, el anterior dejará de funcionar."};
let key="",busy=false;
function show(){
 const app=$("app").value;
 const url=location.origin+"/mcp/"+key;
 $("link").textContent=app==="cc"?'claude mcp add --transport http buildroom '+location.origin+'/mcp --header "Authorization: Bearer '+key+'"':url;
 $("copy").textContent=app==="cc"?say("Copy command","Copiar comando"):say("Copy link","Copiar enlace");
 $("how").textContent=app==="cc"?say("Run the command in your terminal.","Ejecuta el comando en tu terminal."):
 app==="codex"?say("Paste this URL into the Codex MCP server settings.","Pega esta dirección en la configuración del servidor MCP de Codex."):
 say("Open Customize → Connectors → Add custom connector in Claude. Name it Build Room OS, paste your link and choose No sign in.","En Claude abre Customize → Connectors → Add custom connector. Escribe Build Room OS, pega el enlace y elige No sign in.");
 $("next").href="/start?app="+app+"&lang="+(es?"es":"en")+"#s2";
 $("steps").hidden=false;
}
$("app").addEventListener("change",()=>{if(key)show()});
async function go(replace){
 if(busy)return;
 busy=true;$("submit").disabled=true;
 const out=$("out");out.className="msg";out.textContent=say("Checking…","Comprobando…");
 key="";$("link").textContent="";$("steps").hidden=true;
 try{
  const r=await fetch("/join",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:$("name").value,email:$("email").value,code:$("code").value,replace:replace===true})});
  const j=await r.json();
  out.textContent=(es?messages[j.state]:j.message)||say("Please try again.","Inténtalo de nuevo.");
  out.className="msg "+(j.state==="approved"?"ok":"wait");
  if(j.state==="pending"||j.state==="have_link"){
    const lost=j.state==="have_link";
    const b=document.createElement("button");b.type="button";b.className="ghost";
    b.textContent=lost?say("I lost it. Give me a new link","Perdí el enlace. Crear otro"):say("Check again","Volver a consultar");
    b.addEventListener("click",()=>{if($("f").reportValidity())go(lost)});out.append(document.createElement("br"),b);
  }
  if(j.key){key=j.key;show();$("steps").scrollIntoView();}
 } catch(err){out.textContent=say("Could not reach Build Room. Try again.","No hay conexión. Inténtalo de nuevo.");out.className="msg wait";}
 finally{busy=false;$("submit").disabled=false}
}
$("f").addEventListener("submit",e=>{e.preventDefault();go(false)});
$("f").addEventListener("input",e=>{
 if(e.target.id!=="app"){key="";$("link").textContent="";$("steps").hidden=true;$("out").textContent="";}
});
$("copy").addEventListener("click",async()=>{
 try{await navigator.clipboard.writeText($("link").textContent);$("copy").textContent=say("Copied","Copiado")}
 catch{const selection=getSelection();selection.selectAllChildren($("link"));$("copy").textContent=say("Selected. Copy manually.","Seleccionado. Copia manualmente.")}
});
</script></main></body></html>"""

LINK_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Build Room OS · Connect your app</title>""" + STYLE + """</head><body><main>
<h1>Use your private link in Claude or Codex</h1>
<p class="lede">Copy the address from this window. Keep it private and paste it only into your app’s connection settings.</p>
<p><a href="/start?app=codex#s2">Codex setup</a> · <a href="/start?app=cc#s2">Claude Code setup</a> · <a href="/start?lang=es#s1" lang="es">Ver instrucciones en español</a></p>
<div class="card"><h2>Set it up in Claude</h2><ol>
<li><b>Copy your link.</b> It is in the address bar at the top of this window. Click it once so it is all selected, then copy it.</li>
<li>Open <b>Claude</b> (the desktop app, or claude.ai).</li>
<li>Click <b>Customize</b>, then <b>Connectors</b>. On some versions this is under <b>Settings</b>, then <b>Connectors</b>.</li>
<li>Click <b>Add custom connector</b>.</li>
<li>Name it <b>Build Room OS</b> and paste your link.</li>
<li>If Claude asks how to sign in, choose <b>No sign in</b>. Then click <b>Add</b> or <b>Connect</b>, and allow it when Claude asks.</li>
<li>Start a new chat. Open the tools menu under the message box and switch <b>Build Room OS</b> on.</li>
<li>Type: <b>What Build Room sessions do I have?</b></li>
</ol></div>
<div class="card"><h2>Good to know</h2>
<p>Your link is yours alone. Do not post it or share your screen with it showing. If someone else has seen it, ask the Build Room team for a new one.</p>
<p class="small">No link yet? <a href="/join">Get your link here</a>. Still stuck? Bring it to the next Build Room session.</p></div>
</main></body></html>"""

# Browser-only setup. Never echo or store an access key in the server response.
STAGING_LINK_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Connect Build Room OS 2.0 Staging</title>""" + STYLE + """
<style>
body{font-size:17px}main{padding-top:36px}h1{font:500 clamp(32px,6vw,44px)/1.08 Georgia,serif;letter-spacing:-.035em;margin-bottom:14px}
h2{font-size:19px;margin:0}label{margin:0}ol{margin:12px 0 0;padding-left:22px}
textarea{display:block;width:100%;resize:none;color:inherit;overflow-wrap:anywhere}
.buttons{display:flex;flex-wrap:wrap;gap:10px}.buttons button{margin:0;font-size:16px;min-height:46px}
#copy-url{background:#173d3b;color:white;flex-grow:1}#copy-url:disabled{opacity:.6;cursor:wait}
#feedback{margin:12px 0 0;font-size:15px}summary{font-weight:650;cursor:pointer}
#test{border-left:4px solid #dfae5e;padding-left:16px}
</style></head><body><main>
<h1>Connect Build Room OS</h1>
<p class="lede">This page’s address is your private MCP URL. Copy it below and paste it into Claude or Codex.</p>
<noscript>Copy the complete address from your browser, including the private code after /mcp/.</noscript>
<div id="connection" class="card" hidden>
<label for="mcp-url">Your private MCP URL</label>
<textarea class="link" id="mcp-url" rows="3" readonly spellcheck="false" autocomplete="off" autocapitalize="off"></textarea>
<div class="buttons"><button id="copy-url" type="button">Copy MCP URL</button>
<button class="ghost" id="show-url" type="button" aria-pressed="false">Show URL</button></div>
<p id="feedback" role="status">Keep this link private. Copying includes the hidden code.</p></div>
<div id="missing" class="card" hidden>Open the full private link you received. It must include your personal code after <b>/mcp/</b>. Ask the person who invited you to resend it if it’s missing.</div>
<div id="steps">
<details class="card" open><summary>Set up in Claude</summary><ol>
<li>Open <b>Customize → Connectors</b> or <b>Settings → Connectors</b>.</li>
<li>Choose <b>Add custom connector</b>. Name it <b>Build Room OS 2.0 Staging</b>.</li>
<li>Paste the copied URL. Choose <b>No sign in</b> if asked, then connect.</li></ol></details>
<details class="card"><summary>Set up in Codex</summary><ol>
<li>Open <b>Settings → MCP Servers → Add server</b>.</li>
<li>Choose <b>Streamable HTTP</b> and name it <b>buildroom-staging</b>.</li>
<li>Paste the copied URL. Leave authentication fields empty and save.</li></ol></details>
<p>In a new chat, enable only the staging Build Room connector and ask</p>
<p id="test">Check my Build Room staging access with buildroom_status. How many sessions do I have?</p>
<p class="small">Expect 50 sessions. Use a separate folder with test copies.</p>
</div>
<script>
const byId=id=>document.getElementById(id);
const path=location.pathname.replace(/[/]$/,"");
const full=/^[/]mcp[/]br_[A-Za-z0-9_-]{32,64}$/.test(path);
byId("missing").hidden=full;
byId("steps").hidden=!full;
if(full){
 const url=location.origin+path;
 const field=byId("mcp-url"), toggle=byId("show-url"), feedback=byId("feedback");
 const display=shown=>{
   field.disabled=!shown;
   field.value=shown?url:location.origin+"/mcp/br_••••••••••••";
   field.rows=Math.max(2,Math.ceil((field.value.length+2)/Math.max(15,Math.floor((field.clientWidth-26)/10))));
   toggle.textContent=shown?"Hide URL":"Show URL";
   toggle.setAttribute("aria-pressed",String(shown));
 };
 byId("connection").hidden=false;
 display(false);
 toggle.onclick=()=>display(toggle.getAttribute("aria-pressed")!=="true");
 byId("copy-url").onclick=async()=>{
   try{
     await navigator.clipboard.writeText(url);
     display(false);
     feedback.textContent="MCP URL copied. Paste it into the connector settings.";
   }catch{
     display(true);field.focus();field.select();
     feedback.textContent="The full URL is selected. Use your device’s Copy command.";
   }
 };
 document.addEventListener("visibilitychange",()=>{if(document.hidden)display(false)});
}
</script></main></body></html>"""


ADMIN_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Build Room OS: approvals</title>""" + STYLE + """</head><body><main style="max-width:900px">
<h1>Build Room OS approvals</h1><p class="lede" id="state">Enter your admin key.</p><p class="small"><a href="/admin/dashboard">Host dashboard: who is using it, and who needs a nudge</a></p>
<div class="card" id="login"><label for="k">Admin key</label><input id="k" type="password" autocomplete="off"><button id="go" type="button">Open</button></div>
<div class="card" id="sent" hidden><h2 style="margin-top:0">Link to send to <span id="sendwho"></span></h2><div class="link" id="sendlink"></div><button class="ghost" id="sendcopy" type="button">Copy link</button> <a class="ghost" id="sendmail" href="#" style="display:inline-block;text-decoration:none">Email it to them</a><p class="small">This link is shown once. If you leave or refresh this page before copying it, make a new one.</p></div>
<div class="card" id="reqs" hidden><h2 style="margin-top:0">Waiting for approval</h2><div id="pending"></div><h2>Decided</h2><div id="done"></div></div>
<div class="card" id="mems" hidden><h2 style="margin-top:0">Signed up</h2><div id="members"></div></div>
<script>
const $=id=>document.getElementById(id);let KEY='';try{KEY=sessionStorage.getItem('brk')||''}catch(e){}
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(method,body){const r=await fetch('/admin/api',{method,headers:{'Authorization':'Bearer '+KEY,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});return [r.status,await r.json()];}
function row(r,btns){return '<tr><td><b>'+esc(r.name)+'</b><br><span class="small">'+esc(r.email)+'</span></td><td class="small">'+esc((r.at||r.added||'').slice(0,16).replace('T',' '))+'<br>'+esc(r.status||'')+(r.via?' ('+esc(r.via)+')':'')+'</td><td>'+btns+'</td></tr>';}
function b(email,d,label,name){return '<button class="ghost" data-e="'+esc(email)+'" data-n="'+esc(name||'')+'" data-d="'+d+'">'+label+'</button>';}
function mail(to,name,link){const hi=(name||'').trim().split(/\\s+/)[0];const body=[(hi?'Hi '+hi[0].toUpperCase()+hi.slice(1).toLowerCase():'Hi')+',','','Here is your personal Build Room OS link:','',link,'','To set it up:','','1. In Claude, open Settings, then Connectors.','2. If you added Build Room OS before, remove it. An older link no longer works.','3. Choose Add custom connector, name it Build Room OS, and paste the link above.','   Check that what you paste starts with '+location.origin+'/mcp/ . To copy it from this email, select the link text itself and copy that. Do not use Copy link address: on some computers that adds a Google address in front, and the connector will not work.','4. Start a new chat and say: What should I work on next?','','This link is yours alone, so please keep it private. There is no need to ask for another one: each new link switches the previous one off.','','Step by step, with pictures: '+location.origin+'/start','','If anything does not work, reply to this email.'].join('\\n');
return 'mailto:'+encodeURIComponent(to)+'?subject='+encodeURIComponent('Your Build Room OS link')+'&body='+encodeURIComponent(body);}
async function load(){const [s,j]=await api('GET');if(s!==200){$('state').textContent='That admin key is not right.';$('login').hidden=false;return;}
try{sessionStorage.setItem('brk',KEY)}catch(e){}$('login').hidden=true;$('reqs').hidden=false;$('mems').hidden=false;
$('state').textContent='Sign-up is '+(j.open?'open':'closed')+(j.until?' (until '+j.until+', UTC)':'')+'. Approved people get their link when they come back to the sign-up page, or send them one with "Approve and get link". Nothing is emailed for you: use "Email it to them" on the link, which opens your own mail app with the message written.';
const p=j.requests.filter(r=>r.status==='pending'),d=j.requests.filter(r=>r.status!=='pending');
$('pending').innerHTML=p.length?'<table>'+p.map(r=>row(r,b(r.email,'approve','Approve')+b(r.email,'link','Approve and get link',r.name)+b(r.email,'decline','Decline'))).join('')+'</table>':'<p class="small">No one waiting.</p>';
$('done').innerHTML=d.length?'<table>'+d.map(r=>row(r,r.status==='declined'?b(r.email,'approve','Approve instead'):r.status==='approved'?b(r.email,'link','New link (stops the old one)',r.name):'')).join('')+'</table>':'<p class="small">None yet.</p>';
$('members').innerHTML=j.members.length?'<table>'+j.members.map(m=>row(m,m.status==='active'?b(m.email,'lapse','Stop access')+b(m.email,'link','New link (stops the old one)',m.name):b(m.email,'link','Give access back (new link)',m.name))).join('')+'</table>':'<p class="small">No one yet.</p>';}
document.addEventListener('click',async e=>{const t=e.target;if(!t.dataset||!t.dataset.d)return;if(t.dataset.d!=='approve'&&!confirm(t.textContent+' for '+t.dataset.e+'?'))return;
const [s,j]=await api('POST',{email:t.dataset.e,decision:t.dataset.d});if(j.key){$('sendlink').textContent=location.origin+'/mcp/'+j.key;$('sendwho').textContent=t.dataset.e;$('sendmail').href=mail(t.dataset.e,t.dataset.n||'',location.origin+'/mcp/'+j.key);$('sent').hidden=false;$('sent').scrollIntoView({behavior:'smooth',block:'center'});}else if(s!==200){alert(j.error||'That did not work. Try again.');}load();});
$('sendcopy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('sendlink').textContent);$('sendcopy').textContent='Copied';}catch(e){$('sendcopy').textContent='Select the link and copy it';}});
$('go').addEventListener('click',()=>{KEY=$('k').value.trim();load();});if(KEY)load();
</script></main></body></html>"""
