"""AI Momentum Studio connector: self-serve sign-up with instant access for clear payers and admin approval for the rest.

    /join   the builder page: name, email and an access code
    /admin  the owner page: pending requests, approve or decline, a link to send by hand

Settings (host variables):
    BUILDROOM_DATA_DIR            folder that survives restarts (a Railway volume), holds signups.json
    BUILDROOM_JOIN_CODE           the access code; sign-up is closed when it is not set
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
    """signups.json: builders created by sign-up (key fingerprints only) and access requests."""

    def __init__(self, data_dir):
        self.path = Path(data_dir) / "signups.json" if data_dir else None
        self.lock = threading.Lock()
        self._mem = {"builders": [], "requests": []}

    def load(self):
        if not self.path:
            return self._mem
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {"builders": [], "requests": []}

    def save(self, data):
        if not self.path:
            self._mem = data
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    def builders(self):
        return list(self.load().get("builders", []))

    def issue_key(self, email, name, via):
        """Create the builder, or give an existing sign-up builder a new key (the old one stops)."""
        key = "br_" + secrets.token_urlsafe(24)
        with self.lock:
            d = self.load()
            m = next((x for x in d["builders"] if x["email"] == email), None)
            if m:
                m["key_sha256"], m["status"], m["rotated"] = sha(key), "active", now()
            else:
                d["builders"].append({"email": email, "name": name, "key_sha256": sha(key), "status": "active",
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
                m = next((x for x in d["builders"] if x["email"] == email), None)
                if not m:
                    return None
                m["status"] = "lapsed"
            self.save(d)
            return True


class Join:
    def __init__(self, store, existing_emails):
        self.store = store
        self.existing_emails = existing_emails  # callable: emails already on the host's builder list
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
            return 403, {"state": "closed", "message": "Sign-up is closed. Ask the AI Momentum Studio team for your link."}
        name = (body.get("name") or "").strip()[:80]
        email = norm_email(body.get("email"))
        code = (body.get("code") or "").strip().upper()
        if not hmac.compare_digest(code, self.code().upper()):
            return 400, {"state": "bad_code", "message": "That access code is not right. Check it and try again."}
        if not EMAIL.match(email):
            return 400, {"state": "bad_email", "message": "Please enter the email you use for AI Momentum Studio."}
        if email in self.existing_emails():
            return 200, {"state": "already", "message": "You already have a personal link from the AI Momentum Studio team. Use that one, or ask the team for a new one."}
        mine = next((m for m in self.store.builders() if m["email"] == email), None)
        if mine and mine.get("status") != "active":
            # access the team stopped does not come back by signing up again
            return 200, {"state": "declined", "message": "Your AI Momentum Studio access is not current. Please contact the AI Momentum Studio team."}
        if mine and body.get("replace") is not True:
            # A link is shown once and only its fingerprint is kept, so it cannot be shown again. Making a new
            # one stops the old one, which may already be set up in Claude: ask before doing that.
            return 200, {"state": "have_link", "message": "You already have an AI Momentum Studio link, and it is still working. "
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
            return 200, {"state": "declined", "message": "We couldn't match this email to a current subscription. Please contact the AI Momentum Studio team."}
        return 200, {"state": "pending", "message": "Thanks. The AI Momentum Studio team will check your subscription. Come back to this page in a little while and enter the same email to get your link."}

    def admin(self, method, path, key, body):
        if not self.admin_ok(key):
            return 401, {"error": "Admin key required."}
        if method == "GET":
            d = self.store.load()
            return 200, {"open": self.open_now(), "until": os.environ.get("BUILDROOM_JOIN_UNTIL"),
                         "requests": d.get("requests", []),
                         "builders": [{k: m.get(k) for k in ("email", "name", "status", "added", "via")} for m in d.get("builders", [])]}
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
<title>AI Momentum Studio: get your link</title>""" + STYLE + """</head><body><main>
<h1>Get your AI Momentum Studio link</h1><p class="lede">One personal link connects Claude to every AI Momentum Studio build.</p>
<div class="card" id="formcard"><form id="f">
<label for="name">Your name</label><input id="name" autocomplete="name" required>
<label for="email">The email you use for AI Momentum Studio</label><input id="email" type="email" autocomplete="email" required>
<label for="code">Access code</label><input id="code" autocapitalize="characters" required>
<button type="submit">Get my link</button></form><div id="out" role="status" aria-live="polite"></div></div>
<div class="card" id="steps" hidden><h2 style="margin-top:0">Your personal link</h2><p class="small">Keep it to yourself: it is yours alone.</p>
<div class="link" id="link"></div><button class="ghost" id="copy" type="button">Copy link</button>
<h2>Set it up in Claude desktop</h2><ol><li>Open Claude, then <b>Customize</b>, then <b>Connectors</b>. On some versions this is under <b>Settings</b>, then <b>Connectors</b>.</li><li>Click <b>Add custom connector</b>.</li>
<li>Name it <b>AI Momentum Studio</b> and paste your link. Paste it into Claude, not into your browser.</li><li>If Claude asks how to sign in, choose <b>No sign in</b>. Then click <b>Add</b> or <b>Connect</b>, and allow it when Claude asks.</li><li>Start a new chat, open the tools menu under the message box, and switch <b>AI Momentum Studio</b> on.</li>
<li>Type: <b>What AI Momentum Studio builds do I have?</b></li></ol>
<p class="small">Claude Code instead: <span class="link" id="cc"></span></p></div>
<script>
const $=id=>document.getElementById(id);
async function go(replace){const out=$('out');out.className='msg';out.textContent='Checking...';
try{const r=await fetch('/join',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:$('name').value,email:$('email').value,code:$('code').value,replace:replace===true})});
const j=await r.json();out.textContent=j.message||'Something went wrong.';out.className='msg '+(j.state==='approved'?'ok':'wait');
if(j.state==='have_link'){const b=document.createElement('button');b.type='button';b.className='ghost';b.style.marginTop='12px';b.textContent='I lost it. Give me a new link';
b.addEventListener('click',()=>go(true));out.appendChild(document.createElement('br'));out.appendChild(b);}
if(j.key){const url=location.origin+'/mcp/'+j.key;$('link').textContent=url;$('cc').textContent='claude mcp add --transport http studio '+location.origin+'/mcp --header "Authorization: Bearer '+j.key+'"';$('steps').hidden=false;$('steps').scrollIntoView({behavior:'smooth'});}}
catch(err){out.textContent='Could not reach the AI Momentum Studio server. Try again in a moment.';out.className='msg wait';}}
$('f').addEventListener('submit',e=>{e.preventDefault();go(false);});
$('copy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('link').textContent);$('copy').textContent='Copied';}catch(e){}});
</script></main></body></html>"""

WELCOME_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>AI Momentum Studio: you're in</title>""" + STYLE + """</head><body><main>
<h1>Thank you. Your AI Momentum Studio link is below.</h1><p class="lede">One personal link connects Claude to every AI Momentum Studio build.</p>
<!--video--><div class="card"><h2 style="margin-top:0">Start with this short video</h2><p class="small">It walks through the setup below, one click at a time. Every step is also written out on this page.</p>
<video controls preload="metadata" playsinline poster="/media/welcome.jpg" style="display:block;width:100%;aspect-ratio:16/9;border-radius:12px;background:#000;margin-top:10px"><source src="/media/welcome.mp4" type="video/mp4">Your browser cannot play this video. The written steps below cover everything in it.</video></div><!--/video-->
<div class="card"><div id="out" class="msg wait" role="status" aria-live="polite">Confirming your payment...</div></div>
<div class="card" id="steps" hidden><h2 style="margin-top:0">Your personal link</h2><p class="small">Copy it now and keep it to yourself: it is yours alone, and this page shows it once.</p>
<div class="link" id="link"></div><button class="ghost" id="copy" type="button">Copy link</button>
<h2>Set it up in Claude desktop</h2><ol><li>Open Claude, then <b>Customize</b>, then <b>Connectors</b>. On some versions this is under <b>Settings</b>, then <b>Connectors</b>.</li><li>Click <b>Add custom connector</b>.</li>
<li>Name it <b>AI Momentum Studio</b> and paste your link. Paste it into Claude, not into your browser.</li><li>If Claude asks how to sign in, choose <b>No sign in</b>. Then click <b>Add</b> or <b>Connect</b>, and allow it when Claude asks.</li><li>Start a new chat, open the tools menu under the message box, and switch <b>AI Momentum Studio</b> on.</li>
<li>Type: <b>I'm new here. Help me get started.</b></li></ol>
<p class="small">Claude Code, Codex, and every step with more detail: <a href="/start">Start here</a>. You already have your link, so skip its first step.</p>
<h2>Have ChatGPT Skydive on a Mac?</h2><p>Skydive lets ChatGPT work the apps on your Mac while you watch, so it can try the steps above for you. Copy the instructions, open Skydive in the ChatGPT app and paste them in. If it gets stuck, the steps above are all it takes by hand.</p>
<button class="ghost" id="sky" type="button">Copy instructions for Skydive</button>
<p class="small">The instructions include your personal link, so ChatGPT will see it. Use this only on your own Mac, and stay with it while it works. Never give it a password or card details.</p></div>
<script>
const $=id=>document.getElementById(id);const sid=new URLSearchParams(location.search).get('session_id')||'';let tries=0;
function say(t,ok){const o=$('out');o.textContent=t;o.className='msg '+(ok?'ok':'wait');}
async function go(replace){if(!sid){say('This page opens after a payment. If you have paid and do not have your link, contact the AI Momentum Studio team.');return;}
try{const r=await fetch('/welcome/claim',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session_id:sid,replace:replace===true})});const j=await r.json();
if(j.state==='unknown'&&tries++<20){say(j.message);setTimeout(()=>go(false),3000);return;}
if(j.state==='unknown'){say('We could not confirm your payment yet. Refresh this page in a few minutes. If it still does not show, contact the AI Momentum Studio team.');return;}
say(j.message,j.state==='ok');
if(j.state==='sent'){const b=document.createElement('button');b.type='button';b.className='ghost';b.style.marginTop='12px';b.textContent='Give me a new link here';b.addEventListener('click',()=>go(true));$('out').appendChild(document.createElement('br'));$('out').appendChild(b);}
if(j.key){$('link').textContent=location.origin+'/mcp/'+j.key;$('steps').hidden=false;history.replaceState(null,'',location.pathname);}}
catch(e){say('Could not reach the AI Momentum Studio server. Refresh this page in a moment.');}}
$('copy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('link').textContent);$('copy').textContent='Copied';}catch(e){}});
function skyText(){return ['Please set up a connector in the Claude desktop app on this Mac, while I watch.',
'1. Open the Claude desktop app. If it is not installed, stop and tell me.',
'2. Open Customize, then Connectors. On some versions this is under Settings, then Connectors.',
'3. Click Add custom connector.',
'4. Name it AI Momentum Studio. For the address, paste this link exactly: '+$('link').textContent,
'5. If Claude asks how to sign in, choose No sign in. Then click Add or Connect, and allow it when Claude asks.',
'6. Start a new chat in Claude, open the tools menu under the message box, and switch AI Momentum Studio on.',
'7. In that chat, type: I\\'m new here. Help me get started. Then stop and hand it back to me.',
'Put this link only into that one box in Claude, nowhere else. Do not type any password, card or payment details. If anything asks for one, stop and ask me.'].join('\\n');}
$('sky').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(skyText());$('sky').textContent='Copied. Now paste it into Skydive';}catch(e){}});
go(false);
</script></main></body></html>"""

LINK_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Momentum Studio: this link goes into Claude</title>""" + STYLE + """</head><body><main>
<h1>This link goes into Claude, not your browser</h1>
<p class="lede">Nothing is wrong. Your AI Momentum Studio link is not a web page, so there is nothing to see here. Copy it and paste it into Claude like this.</p>
<div class="card"><h2>Set it up in Claude</h2><ol>
<li><b>Copy your link.</b> It is in the address bar at the top of this window. Click it once so it is all selected, then copy it.</li>
<li>Open <b>Claude</b> (the desktop app, or claude.ai).</li>
<li>Click <b>Customize</b>, then <b>Connectors</b>. On some versions this is under <b>Settings</b>, then <b>Connectors</b>.</li>
<li>Click <b>Add custom connector</b>.</li>
<li>Name it <b>AI Momentum Studio</b> and paste your link.</li>
<li>If Claude asks how to sign in, choose <b>No sign in</b>. Then click <b>Add</b> or <b>Connect</b>, and allow it when Claude asks.</li>
<li>Start a new chat. Open the tools menu under the message box and switch <b>AI Momentum Studio</b> on.</li>
<li>Type: <b>What AI Momentum Studio builds do I have?</b></li>
</ol></div>
<div class="card"><h2>Good to know</h2>
<p>Your link is yours alone. Do not post it or share your screen with it showing. If someone else has seen it, ask the AI Momentum Studio team for a new one.</p>
<p class="small">No link yet? <a href="/join">Get your link here</a>. Still stuck? Contact the AI Momentum Studio team.</p></div>
</main></body></html>"""

ADMIN_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Momentum Studio: approvals</title>""" + STYLE + """</head><body><main style="max-width:900px">
<h1>AI Momentum Studio approvals</h1><p class="lede" id="state">Enter your admin key.</p><p class="small"><a href="/admin/dashboard">Owner dashboard: who is using it, and who has gone quiet</a></p>
<div class="card" id="login"><label for="k">Admin key</label><input id="k" type="password" autocomplete="off"><button id="go" type="button">Open</button></div>
<div class="card" id="sent" hidden><h2 style="margin-top:0">Link to send to <span id="sendwho"></span></h2><div class="link" id="sendlink"></div><button class="ghost" id="sendcopy" type="button">Copy link</button> <a class="ghost" id="sendmail" href="#" style="display:inline-block;text-decoration:none">Email it to them</a><p class="small">This link is shown once. If you leave or refresh this page before copying it, make a new one.</p></div>
<div class="card" id="reqs" hidden><h2 style="margin-top:0">Waiting for approval</h2><div id="pending"></div><h2>Decided</h2><div id="done"></div></div>
<div class="card" id="mems" hidden><h2 style="margin-top:0">Signed up</h2><div id="builders"></div></div>
<div class="card" id="pay" hidden><h2 style="margin-top:0">Payments</h2><p class="small" id="paymode"></p><div id="paymembers"></div><h2>Needs a look</h2><div id="payreview"></div></div>
<script>
const $=id=>document.getElementById(id);let KEY='';try{KEY=sessionStorage.getItem('brk')||''}catch(e){}
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function api(method,body){const r=await fetch('/admin/api',{method,headers:{'Authorization':'Bearer '+KEY,'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});return [r.status,await r.json()];}
function row(r,btns){return '<tr><td><b>'+esc(r.name)+'</b><br><span class="small">'+esc(r.email)+'</span></td><td class="small">'+esc((r.at||r.added||'').slice(0,16).replace('T',' '))+'<br>'+esc(r.status||'')+(r.via?' ('+esc(r.via)+')':'')+'</td><td>'+btns+'</td></tr>';}
function b(email,d,label,name){return '<button class="ghost" data-e="'+esc(email)+'" data-n="'+esc(name||'')+'" data-d="'+d+'">'+label+'</button>';}
function mail(to,name,link){const hi=(name||'').trim().split(/\\s+/)[0];const body=[(hi?'Hi '+hi[0].toUpperCase()+hi.slice(1).toLowerCase():'Hi')+',','','Here is your personal AI Momentum Studio link:','',link,'','To set it up:','','1. In Claude, open Settings, then Connectors.','2. If you added AI Momentum Studio before, remove it. An older link no longer works.','3. Choose Add custom connector, name it AI Momentum Studio, and paste the link above.','   Check that what you paste starts with '+location.origin+'/mcp/ . To copy it from this email, select the link text itself and copy that. Do not use Copy link address: on some computers that adds a Google address in front, and the connector will not work.','4. Start a new chat and say: What should I work on next?','','This link is yours alone, so please keep it private. There is no need to ask for another one: each new link switches the previous one off.','','Step by step, with pictures: '+location.origin+'/start','','If anything does not work, reply to this email.'].join('\\n');
return 'mailto:'+encodeURIComponent(to)+'?subject='+encodeURIComponent('Your AI Momentum Studio link')+'&body='+encodeURIComponent(body);}
async function load(){const [s,j]=await api('GET');if(s!==200){$('state').textContent='That admin key is not right.';$('login').hidden=false;return;}
try{sessionStorage.setItem('brk',KEY)}catch(e){}$('login').hidden=true;$('reqs').hidden=false;$('mems').hidden=false;
$('state').textContent='Sign-up is '+(j.open?'open':'closed')+(j.until?' (until '+j.until+', UTC)':'')+'. Approved people get their link when they come back to the sign-up page, or send them one with "Approve and get link". Nothing is emailed for you: use "Email it to them" on the link, which opens your own mail app with the message written.';
const p=j.requests.filter(r=>r.status==='pending'),d=j.requests.filter(r=>r.status!=='pending');
$('pending').innerHTML=p.length?'<table>'+p.map(r=>row(r,b(r.email,'approve','Approve')+b(r.email,'link','Approve and get link',r.name)+b(r.email,'decline','Decline'))).join('')+'</table>':'<p class="small">No one waiting.</p>';
$('done').innerHTML=d.length?'<table>'+d.map(r=>row(r,r.status==='declined'?b(r.email,'approve','Approve instead'):r.status==='approved'?b(r.email,'link','New link (stops the old one)',r.name):'')).join('')+'</table>':'<p class="small">None yet.</p>';
loadPay();
$('builders').innerHTML=j.builders.length?'<table>'+j.builders.map(m=>row(m,m.status==='active'?b(m.email,'lapse','Stop access')+b(m.email,'link','New link (stops the old one)',m.name):b(m.email,'link','Give access back (new link)',m.name))).join('')+'</table>':'<p class="small">No one yet.</p>';}
const MODES={observe:'Watching only: payments are recorded here, and no one\\'s access changes because of them.',enforce:'On: payments decide access, except for builders marked Manual.',off:'Off: payment events are ignored.'};
function pb(o,label){return '<button class="ghost" data-pay=\\''+esc(JSON.stringify(o))+'\\'>'+label+'</button>';}
async function loadPay(){const r=await fetch('/admin/billing',{headers:{'Authorization':'Bearer '+KEY}});if(r.status!==200)return;const j=await r.json();$('pay').hidden=false;
$('paymode').textContent=MODES[j.mode]||j.mode;
$('paymembers').innerHTML=j.builders.length?'<table>'+j.builders.map(m=>'<tr><td><b>'+esc(m.email)+'</b><br><span class="small">'+(m.manual?'Manual: payments ignored':'Payments say: '+esc(m.payments_say))+(m.delivery==='waiting'?'<br><b>New buyer: link not sent yet. Use Email a new link.</b>':m.delivery==='sent'?'<br>New buyer: link emailed':m.delivery==='shown'?'<br>New buyer: link shown after payment':'')+'</span></td><td class="small">paid through '+esc(m.paid_through||'-')+(m.reason?'<br>'+esc(m.reason):'')+(m.file?'<br>Studio File set up '+esc(m.file.slice(0,10)):'')+(m.failed_at?'<br>last failed '+esc(m.failed_at.slice(0,10)):'')+'</td><td>'+pb({action:'manual',email:m.email,on:!m.manual},m.manual?'Follow payments':'Mark Manual')+pb({action:'resend',email:m.email},'Email a new link')+(m.file?pb({action:'new_file',email:m.email},'Allow a new file'):'')+'</td></tr>').join('')+'</table>':'<p class="small">No payments recorded yet.</p>';
$('payreview').innerHTML=j.review.length?'<table>'+j.review.map(r=>'<tr><td><b>'+esc(r.email||'no email')+'</b><br><span class="small">'+esc(r.note)+'</span></td><td class="small">'+esc((r.at||'').slice(0,16).replace('T',' '))+'<br>'+esc(r.type)+'</td><td>'+(r.customer?pb({action:'link',customer:r.customer},'Link to builder'):'')+pb({action:'dismiss',event:r.event},'Dismiss')+'</td></tr>').join('')+'</table>':'<p class="small">Nothing to look at.</p>';}
document.addEventListener('click',async e=>{const t=e.target;if(!t.dataset||!t.dataset.pay)return;const o=JSON.parse(t.dataset.pay);
if(o.action==='link'){const em=prompt('Builder email for this Stripe customer:');if(!em)return;o.email=em;}
if(o.action==='new_file'&&!confirm('Allow '+o.email+' to start a new Studio File? Their current file will stop working with AI Momentum Studio. Do this only when they have asked, for a different business or a lost file.'))return;
if(o.action==='resend'&&!confirm('Email a new link to '+o.email+'? Their old link will stop working.'))return;
const r=await fetch('/admin/billing',{method:'POST',headers:{'Authorization':'Bearer '+KEY,'Content-Type':'application/json'},body:JSON.stringify(o)});
if(o.action==='resend'){const j=await r.json();alert(j.message||j.error||'That did not work. Try again.');}loadPay();});
document.addEventListener('click',async e=>{const t=e.target;if(!t.dataset||!t.dataset.d)return;if(t.dataset.d!=='approve'&&!confirm(t.textContent+' for '+t.dataset.e+'?'))return;
const [s,j]=await api('POST',{email:t.dataset.e,decision:t.dataset.d});if(j.key){$('sendlink').textContent=location.origin+'/mcp/'+j.key;$('sendwho').textContent=t.dataset.e;$('sendmail').href=mail(t.dataset.e,t.dataset.n||'',location.origin+'/mcp/'+j.key);$('sent').hidden=false;$('sent').scrollIntoView({behavior:'smooth',block:'center'});}else if(s!==200){alert(j.error||'That did not work. Try again.');}load();});
$('sendcopy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('sendlink').textContent);$('sendcopy').textContent='Copied';}catch(e){$('sendcopy').textContent='Select the link and copy it';}});
$('go').addEventListener('click',()=>{KEY=$('k').value.trim();load();});if(KEY)load();
</script></main></body></html>"""
