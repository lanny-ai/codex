"""AI Momentum Studio connector: self-serve sign-up with instant access for clear payers and admin approval for the rest.

    /join   the builder page: name, email and an access code
    /admin  the owner page: pending requests, approve or decline, a link to send by hand

Settings (host variables):
    BUILDROOM_DATA_DIR            folder that survives restarts (a Railway volume), holds signups.json
    BUILDROOM_JOIN_CODE           the access code; sign-up is closed when it is not set
    BUILDROOM_JOIN_UNTIL          last day sign-up is open (YYYY-MM-DD, UTC); closed after it
    BUILDROOM_PREAPPROVED         JSON list of sha256(lowercase email) for instant access; no emails are stored
    BUILDROOM_ADMIN_KEY_SHA256    sha256 of the owner's admin key
    BUILDROOM_SUPPORT_EMAIL       optional address for help. When set, the pages, the sign-up messages and the
                                  connector's refusals add an "Or email" line; when not set, nothing extra shows.
Every page and message here speaks English or Spanish: ?lang=es or ?lang=en first, then the browser's Accept-Language.
Standard library only.
"""
import hashlib, hmac, html, json, os, re, secrets, threading, time
from datetime import date, datetime, timezone
from pathlib import Path

EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,24}$")
SUPPORT = re.compile(r"[^@\s<>\"'&]{1,64}@[^@\s<>\"'&]{1,190}\.[A-Za-z]{2,24}")


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def norm_email(e):
    return (e or "").strip().lower()


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------- language and help
def pick_lang(query="", accept=""):
    """"es" or "en": ?lang= wins, then the browser's Accept-Language (the most wanted of the two), else English."""
    m = re.search(r"(?:^|[?&])lang=(en|es)\b", query or "")
    if m:
        return m.group(1)
    best, lang = 0.0, "en"
    for part in (accept or "").split(",")[:20]:
        tag, _, rest = part.strip().partition(";")
        q = re.search(r"q=([0-9.]+)", rest)
        try:
            weight = float(q.group(1)) if q else 1.0
        except ValueError:
            weight = 0.0
        prim = tag.strip().lower().split("-")[0]
        if prim in ("en", "es") and weight > best:
            best, lang = weight, prim
    return lang


def support_address():
    """The host's help address (BUILDROOM_SUPPORT_EMAIL), or "" when it is not set or is not an address."""
    a = os.environ.get("BUILDROOM_SUPPORT_EMAIL", "").strip()
    return a if SUPPORT.fullmatch(a) else ""


HELP = {"en": "Need help? Contact the AI Momentum Studio team.",
        "es": "¿Necesitas ayuda? Escribe al equipo de AI Momentum Studio."}
HELP_MAIL = {"en": "Or email {a}.", "es": "O escribe a {a}."}


def help_text(lang="en"):
    """The help line as plain text, for messages."""
    lang = "es" if lang == "es" else "en"
    a = support_address()
    return HELP[lang] + (" " + HELP_MAIL[lang].format(a=a) if a else "")


def help_mail_html(lang="en"):
    """Only the "Or email" part, as HTML, or "" when no address is set."""
    a = support_address()
    if not a:
        return ""
    e = html.escape(a)
    return HELP_MAIL["es" if lang == "es" else "en"].format(a=f'<a href="mailto:{e}">{e}</a>')


def help_html(lang="en"):
    lang = "es" if lang == "es" else "en"
    mail = help_mail_html(lang)
    return html.escape(HELP[lang]) + (" " + mail if mail else "")


# What the sign-up page says back. The help line is added where someone may be stuck.
MESSAGES = {
    "en": {
        "slow_down": "Too many tries. Wait ten minutes and try again.",
        "closed": "Sign-up is closed right now, so this page cannot give out a link.",
        "bad_code": "That access code is not right. Check it and try again.",
        "bad_email": "Please enter the email you use for AI Momentum Studio.",
        "already": "Your email is already on the AI Momentum Studio team's own list, so your personal link comes from the team, not from this page. "
                   "Search your email for \"AI Momentum Studio link\". If you cannot find it, ask for a new one.",
        "stopped": "Your AI Momentum Studio access is not current.",
        "declined": "We couldn't match this email to a current subscription.",
        "have_link": "You already have an AI Momentum Studio link, and it is still working. If you set it up in Claude, you do not need to do "
                     "anything. A new link will switch your old one off, and you would have to add the new one to Claude again.",
        "approved": "You're in. Here is your personal link.",
        "replaced": "Here is your new personal link. Your old one no longer works.",
        "approved_later": "You're approved. Here is your personal link.",
        "pending": "Thanks. Your request is waiting for AI Momentum Studio team, who check each one by hand, so it can take a while. "
                   "Come back to this page later and enter the same email: once you are approved, your link appears here. "
                   "The team may also email it to you, with the subject \"Your AI Momentum Studio link\".",
    },
    "es": {
        "slow_down": "Demasiados intentos. Espera diez minutos y vuelve a intentarlo.",
        "closed": "El registro está cerrado por ahora, así que esta página no puede dar un enlace.",
        "bad_code": "Ese código de sala no es correcto. Revísalo con tu anfitrión y vuelve a intentarlo.",
        "bad_email": "Escribe el correo que usas para AI Momentum Studio.",
        "already": "Tu correo ya está en la lista del equipo de AI Momentum Studio, así que tu enlace personal te lo da el equipo, no esta página. "
                   "Busca en tu correo \"AI Momentum Studio link\". Si no lo encuentras, pide uno nuevo.",
        "stopped": "Tu acceso an AI Momentum Studio no está vigente.",
        "declined": "No pudimos relacionar este correo con una membresía vigente.",
        "have_link": "Ya tienes un enlace de AI Momentum Studio, y sigue funcionando. Si ya lo configuraste en Claude, no tienes que hacer nada. "
                     "Un enlace nuevo desactiva el anterior, y tendrías que volver a agregar el nuevo a Claude.",
        "approved": "Ya estás dentro. Aquí está tu enlace personal.",
        "replaced": "Aquí está tu enlace personal nuevo. El anterior ya no funciona.",
        "approved_later": "Ya te aprobaron. Aquí está tu enlace personal.",
        "pending": "Gracias. Tu solicitud está esperando al equipo de AI Momentum Studio, que revisa cada una a mano, así que puede tardar. "
                   "Vuelve a esta página más tarde y escribe el mismo correo: cuando te aprueben, tu enlace aparecerá aquí. "
                   "El equipo también puede enviártelo por correo, con el asunto \"Your AI Momentum Studio link\".",
    },
}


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

    def set_test(self, email, on):
        """Mark an account as a test account, or count it again. A signed-up builder's entry carries "test": true. An
        account on the host's own list (whose entry this file does not hold) is kept by email in "test_accounts"."""
        with self.lock:
            d = self.load()
            m = next((x for x in d.get("builders", []) if x["email"] == email), None)
            if m is not None:
                if on:
                    m["test"] = True
                else:
                    m.pop("test", None)
            rest = [e for e in d.get("test_accounts", []) if e != email] + ([email] if on and m is None else [])
            if rest:
                d["test_accounts"] = sorted(rest)
            else:
                d.pop("test_accounts", None)
            self.save(d)
            return True

    def test_emails(self):
        """Every account marked as a test account."""
        d = self.load()
        return {m["email"] for m in d.get("builders", []) if m.get("test")} | set(d.get("test_accounts", []))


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

    def submit(self, ip, body, lang="en"):
        """Returns (http_status, json). The message is in the builder's language (lang: "en" or "es")."""
        m = MESSAGES["es" if lang == "es" else "en"]
        say = lambda state, **x: {"state": state, "message": m[state], **x}  # noqa: E731
        helped = lambda state, **x: {"state": state, "message": m[state] + " " + help_text(lang), **x}  # noqa: E731
        if self.limited(ip):
            return 429, helped("slow_down")
        if not self.open_now():
            return 403, helped("closed")
        name = (body.get("name") or "").strip()[:80]
        email = norm_email(body.get("email"))
        code = (body.get("code") or "").strip().upper()
        if not hmac.compare_digest(code, self.code().upper()):
            return 400, say("bad_code")
        if not EMAIL.match(email):
            return 400, say("bad_email")
        if email in self.existing_emails():
            return 200, helped("already")
        mine = next((m_ for m_ in self.store.builders() if m_["email"] == email), None)
        if mine and mine.get("status") != "active":
            # access the team stopped does not come back by signing up again
            return 200, {"state": "declined", "message": m["stopped"] + " " + help_text(lang)}
        if mine and body.get("replace") is not True:
            # A link is shown once and only its fingerprint is kept, so it cannot be shown again. Making a new
            # one stops the old one, which may already be set up in Claude: ask before doing that.
            return 200, say("have_link")
        if mine or self.preapproved(email):
            return 200, {"state": "approved", "key": self.store.issue_key(email, name, "instant"),
                         "message": m["replaced"] if mine else m["approved"]}
        r = self.store.request(email, name)
        if r["status"] == "approved":
            return 200, {"state": "approved", "key": self.store.issue_key(email, name, "approved"), "message": m["approved_later"]}
        if r["status"] == "declined":
            return 200, helped("declined")
        return 200, helped("pending")

    def admin(self, method, path, key, body):
        if not self.admin_ok(key):
            return 401, {"error": "Admin key required."}
        if method == "GET":
            d = self.store.load()
            return 200, {"open": self.open_now(), "until": os.environ.get("BUILDROOM_JOIN_UNTIL"),
                         "requests": d.get("requests", []),
                         "builders": [{**{k: m.get(k) for k in ("email", "name", "status", "added", "via")}, "test": bool(m.get("test"))}
                                     for m in d.get("builders", [])],
                         "test_accounts": sorted(self.store.test_emails())}
        email, decision = norm_email(body.get("email")), body.get("decision")
        if decision in ("test", "untest"):
            # A test account (the host's own, a demo) is left out of every count on the dashboard and in the digest.
            if not EMAIL.match(email):
                return 400, {"error": "Give the email of the account to mark."}
            self.store.set_test(email, decision == "test")
            return 200, {"ok": True, "test": decision == "test"}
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
.need h2{margin:0 0 4px;font-size:21px}.need ul{margin:6px 0 0;padding-left:22px}.need li{margin:6px 0}
.warn{background:var(--waitbg);color:var(--wait);border-radius:10px;padding:12px 14px;margin:12px 0 4px}.warn b{color:inherit}
.code{display:flex;align-items:stretch;margin:10px 0 14px;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:#0f1424}
.code code{flex:1 1 auto;min-width:0;display:block;font:15px/1.45 ui-monospace,Menlo,monospace;color:#e6eaf6;padding:12px 14px;white-space:pre-wrap;overflow-wrap:anywhere}
.code button{flex:none;margin:0;border-radius:0;min-height:0;padding:0 16px;font-size:16px;background:#1c2440;color:#fff}
.langs{display:flex;justify-content:flex-end;margin:0 0 4px;font-size:16px}.langs a{color:inherit;font-weight:600}
.phone{display:none}.touch .phone{display:block}
h2{line-height:1.25}
</style>"""
TOUCH = "<script>try{if(matchMedia('(hover: none) and (pointer: coarse)').matches)document.documentElement.classList.add('touch')}catch(e){}</script>"


def _fill(tpl, words):
    """Put a language's words into a page: [[key]] becomes words[key]."""
    return re.sub(r"\[\[([a-z0-9_]+)\]\]", lambda m: words[m.group(1)], tpl)


# Steps shared by the sign-up page and the page a link opens in a browser. App menu names stay in English: that is what the apps show.
STEPS = {
    "en": {"c1": "Open Claude, then <b>Customize</b>, then <b>Connectors</b>. On some versions this is under <b>Settings</b>, then <b>Connectors</b>.",
           "c2": "Click <b>Add custom connector</b>.",
           "c3": "Name it <b>AI Momentum Studio</b> and paste your link. Paste it into Claude, not into your browser.",
           "c4": "If Claude asks how to sign in, choose <b>No sign in</b>. Then click <b>Add</b> or <b>Connect</b>, and allow it when Claude asks.",
           "c5": "Start a new chat, open the tools menu under the message box, and switch <b>AI Momentum Studio</b> on.",
           "c6": "Type: <b>I'm new here. Help me get started.</b> You should see a short welcome and one question about your website. That means it works.",
           "x2": "In the Codex IDE extension or the ChatGPT desktop app: open the gear menu or <b>Settings</b>, then <b>MCP servers</b>, then <b>Add server</b>. "
                 "Name it <b>studio</b>, choose <b>Streamable HTTP</b>, and paste your link as the URL.",
           "new": "I'm new here. Help me get started.", "copy": "Copy", "copied": "Copied"},
    "es": {"c1": "Abre Claude y elige <b>Customize</b> y luego <b>Connectors</b>. En algunas versiones está en <b>Settings</b> y luego <b>Connectors</b>.",
           "c2": "Haz clic en <b>Add custom connector</b>.",
           "c3": "Ponle de nombre <b>AI Momentum Studio</b> y pega tu enlace. Pégalo en Claude, no en tu navegador.",
           "c4": "Si Claude pregunta cómo iniciar sesión, elige <b>No sign in</b> (sin inicio de sesión). Luego haz clic en <b>Add</b> o <b>Connect</b>, y permítelo cuando Claude lo pida.",
           "c5": "Empieza un chat nuevo, abre el menú de herramientas debajo de la casilla de mensajes y activa <b>AI Momentum Studio</b>.",
           "c6": "Escribe: <b>Soy nuevo aquí. Ayúdame a empezar.</b> Deberías ver una breve bienvenida y una pregunta sobre tu sitio web. Eso significa que funciona.",
           "x2": "En la extensión de Codex para el editor (IDE) o en la app de escritorio de ChatGPT: abre el menú del engranaje o <b>Settings</b>, luego <b>MCP servers</b> "
                 "y luego <b>Add server</b>. Ponle de nombre <b>studio</b>, elige <b>Streamable HTTP</b> y pega tu enlace como URL.",
           "new": "Soy nuevo aquí. Ayúdame a empezar.", "copy": "Copiar", "copied": "Copiado"},
}

JOIN_WORDS = {
    "en": {"lang": "en", "title": "AI Momentum Studio: get your link", "switch": '<a href="?lang=es" lang="es" hreflang="es">Español</a>',
           "h1": "Get your AI Momentum Studio link",
           "lede": "One personal link connects Claude to every AI Momentum Studio build. Setup is three steps and about ten minutes, on a computer.",
           "phone": "Do the setup on your computer. You can read along here.",
           "need_h": "Before you start",
           "need1": "<b>A computer.</b> The setup is done on a computer, not on a phone.",
           "need2": "<b>Claude on a paid plan, or Codex.</b> Claude needs a paid plan to add a connector.",
           "need3": "<b>The email you use for AI Momentum Studio,</b> and your access code.",
           "l_name": "Your name", "l_email": "The email you use for AI Momentum Studio", "l_code": "Access code", "go": "Get my link",
           "s_h": "Your personal link",
           "s_warn": "<b>Copy it now and keep it somewhere safe.</b> This page shows it once. If you close or refresh this page, you will need a new link, "
                     "and a new link switches this one off.",
           "copy_link": "Copy link", "s_private": "It is yours alone. It goes into Claude or Codex, not into your web browser.",
           "c_h": "Add it to the Claude app", "c_sub": "The Claude desktop app or claude.ai.",
           "x_h": "Using Codex instead", "x1": "In a terminal, run this line:",
           "x3": "Then start a new chat in Codex and type: <b>I'm new here. Help me get started.</b>",
           "k_h": "Using Claude Code instead", "k1": "Paste this into your terminal and press Enter. It adds AI Momentum Studio for every folder on this computer.",
           "k2": "Then start Claude Code in the folder for your business and type: <b>I'm new here. Help me get started.</b>",
           "more": 'Every step, with more detail: <a href="/start">Start here</a>.'},
    "es": {"lang": "es", "title": "AI Momentum Studio: obtén tu enlace", "switch": '<a href="?lang=en" lang="en" hreflang="en">English</a>',
           "h1": "Obtén tu enlace de AI Momentum Studio",
           "lede": "Un solo enlace personal conecta Claude con cada sesión de AI Momentum Studio. La configuración son tres pasos y unos diez minutos, en una computadora.",
           "phone": "Haz la configuración en tu computadora. Aquí puedes ir leyendo.",
           "need_h": "Antes de empezar",
           "need1": "<b>Una computadora.</b> La configuración se hace en una computadora, no en un teléfono.",
           "need2": "<b>Claude con un plan de pago, o Codex.</b> Claude necesita un plan de pago para agregar un conector.",
           "need3": "<b>El correo que usas para AI Momentum Studio,</b> y el código de sala que te da tu anfitrión.",
           "l_name": "Tu nombre", "l_email": "El correo que usas para AI Momentum Studio", "l_code": "Código de sala (te lo da tu anfitrión)", "go": "Obtener mi enlace",
           "s_h": "Tu enlace personal",
           "s_warn": "<b>Cópialo ahora y guárdalo en un lugar seguro.</b> Esta página lo muestra una sola vez. Si cierras o actualizas esta página, necesitarás "
                     "un enlace nuevo, y un enlace nuevo desactiva este.",
           "copy_link": "Copiar enlace", "s_private": "Es solo tuyo. Va en Claude o en Codex, no en tu navegador web.",
           "c_h": "Agrégalo a la app de Claude", "c_sub": "La app de escritorio de Claude o claude.ai.",
           "x_h": "Si usas Codex", "x1": "En una terminal, ejecuta esta línea:",
           "x3": "Luego empieza un chat nuevo en Codex y escribe: <b>Soy nuevo aquí. Ayúdame a empezar.</b>",
           "k_h": "Si usas Claude Code", "k1": "Pega esto en tu terminal y presiona Enter. Agrega AI Momentum Studio para todas las carpetas de esta computadora.",
           "k2": "Luego abre Claude Code en la carpeta de tu negocio y escribe: <b>Soy nuevo aquí. Ayúdame a empezar.</b>",
           "more": 'Cada paso, con más detalle: <a href="/start?lang=es">Empieza aquí</a>.'},
}
JOIN_JS = {
    "en": {"checking": "Checking...", "wrong": "Something went wrong.", "lost": "I lost it. Give me a new link", "copied": "Copied",
           "unreachable": "Could not reach the AI Momentum Studio server. Try again in a moment."},
    "es": {"checking": "Revisando...", "wrong": "Algo salió mal.", "lost": "Lo perdí. Dame un enlace nuevo", "copied": "Copiado",
           "unreachable": "No se pudo conectar con el servidor de AI Momentum Studio. Vuelve a intentarlo en un momento."},
}

JOIN_TEMPLATE = """<!doctype html><html lang="[[lang]]"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>[[title]]</title>""" + STYLE + TOUCH + """</head><body><main>
<div class="langs">[[switch]]</div>
<h1>[[h1]]</h1><p class="lede">[[lede]]</p><p class="msg wait phone">[[phone]]</p>
<div class="card need" id="need"><h2>[[need_h]]</h2><ul><li>[[need1]]</li><li>[[need2]]</li><li>[[need3]]</li></ul></div>
<div class="card" id="formcard"><form id="f">
<label for="name">[[l_name]]</label><input id="name" autocomplete="name" required>
<label for="email">[[l_email]]</label><input id="email" type="email" autocomplete="email" required>
<label for="code">[[l_code]]</label><input id="code" autocapitalize="characters" required>
<button type="submit">[[go]]</button></form><div id="out" role="status" aria-live="polite"></div></div>
<div class="card" id="steps" hidden><h2 style="margin-top:0">[[s_h]]</h2><p class="warn" id="once">[[s_warn]]</p>
<div class="link" id="link"></div><button class="ghost" id="copy" type="button" data-copy="link">[[copy_link]]</button>
<p class="small">[[s_private]]</p>
<h2>[[c_h]]</h2><p class="small">[[c_sub]]</p><ol id="claude-steps"><li>[[c1]]</li><li>[[c2]]</li><li>[[c3]]</li><li>[[c4]]</li><li>[[c5]]</li><li>[[c6]]</li></ol>
<h2>[[x_h]]</h2><p>[[x1]]</p><div class="code"><code id="cx"></code><button type="button" data-copy="cx">[[copy]]</button></div>
<p>[[x2]]</p><p>[[x3]]</p>
<h2>[[k_h]]</h2><p>[[k1]]</p><div class="code"><code id="cc"></code><button type="button" id="cccopy" data-copy="cc">[[copy]]</button></div>
<p>[[k2]]</p><p class="small">[[more]]</p></div>
<p class="small" id="help">[[help]]</p>
<script>
const T=[[js]];const $=id=>document.getElementById(id);const LANG=document.documentElement.lang;
async function go(replace){const out=$('out');out.className='msg';out.textContent=T.checking;
try{const r=await fetch('/join',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:$('name').value,email:$('email').value,code:$('code').value,replace:replace===true,lang:LANG})});
const j=await r.json();out.textContent=j.message||T.wrong;out.className='msg '+(j.state==='approved'?'ok':'wait');
if(j.state==='have_link'){const b=document.createElement('button');b.type='button';b.className='ghost';b.style.marginTop='12px';b.textContent=T.lost;
b.addEventListener('click',()=>go(true));out.appendChild(document.createElement('br'));out.appendChild(b);}
if(j.key){const url=location.origin+'/mcp/'+j.key;$('link').textContent=url;$('cx').textContent='codex mcp add studio --url "'+url+'"';
$('cc').textContent='claude mcp add --transport http --scope user studio '+location.origin+'/mcp --header "Authorization: Bearer '+j.key+'"';
$('steps').hidden=false;$('steps').scrollIntoView({behavior:'smooth'});}}
catch(err){out.textContent=T.unreachable;out.className='msg wait';}}
$('f').addEventListener('submit',e=>{e.preventDefault();go(false);});
document.addEventListener('click',async e=>{const b=e.target.closest('[data-copy]');if(!b)return;try{await navigator.clipboard.writeText($(b.dataset.copy).textContent);b.textContent=T.copied;}catch(err){}});
</script></main></body></html>"""


def join_page(lang="en"):
    """The sign-up page in English or Spanish. The help line follows BUILDROOM_SUPPORT_EMAIL, read each time."""
    lang = "es" if lang == "es" else "en"
    words = {**STEPS[lang], **JOIN_WORDS[lang], "help": help_html(lang), "js": json.dumps({**JOIN_JS[lang]}, ensure_ascii=False)}
    return _fill(JOIN_TEMPLATE, words)


JOIN_PAGE = join_page("en")

LINK_WORDS = {
    "en": {"lang": "en", "title": "AI Momentum Studio: this link goes into Claude", "switch": '<a href="?lang=es" lang="es" hreflang="es">Español</a>',
           "h1": "This link goes into Claude, not your web browser",
           "lede": "Nothing is wrong. Your AI Momentum Studio link is not a web page, so there is nothing to see here. Copy it, then add it to Claude like this.",
           "phone": "Do the setup on your computer. You can read along here.",
           "copy_h": "1. Copy your link", "copy_p": "Your link is the address of this page, and it is yours alone.", "copy_btn": "Copy my link",
           "copy_alt": "If the button does not work, click the address bar at the top of this window once so it is all selected, then copy it.",
           "c_h": "2. Add it to the Claude app", "c_sub": "The Claude desktop app or claude.ai.",
           "o_h": "Using Codex or Claude Code instead?", "x1": "Codex, in a terminal:",
           "k1": "Claude Code, in a terminal. It adds AI Momentum Studio for every folder on this computer:",
           "o3": "Then start a new chat and type: <b>I'm new here. Help me get started.</b>",
           "good_h": "Good to know",
           "good1": "Your link is yours alone. Do not post it or share your screen with it showing. If someone else has seen it, get a new one on the "
                    "join page: a new link switches the old one off.",
           "good2": 'No link yet? <a href="/join">Get your link here</a>.', "selectit": "Select the address bar and copy it"},
    "es": {"lang": "es", "title": "AI Momentum Studio: este enlace va en Claude", "switch": '<a href="?lang=en" lang="en" hreflang="en">English</a>',
           "h1": "Este enlace va en Claude, no en tu navegador web",
           "lede": "No pasa nada malo. Tu enlace de AI Momentum Studio no es una página web, así que aquí no hay nada que ver. Cópialo y agrégalo a Claude así.",
           "phone": "Haz la configuración en tu computadora. Aquí puedes ir leyendo.",
           "copy_h": "1. Copia tu enlace", "copy_p": "Tu enlace es la dirección de esta página, y es solo tuyo.", "copy_btn": "Copiar mi enlace",
           "copy_alt": "Si el botón no funciona, haz clic una vez en la barra de direcciones arriba de esta ventana para seleccionarla toda, y cópiala.",
           "c_h": "2. Agrégalo a la app de Claude", "c_sub": "La app de escritorio de Claude o claude.ai.",
           "o_h": "¿Usas Codex o Claude Code?", "x1": "Codex, en una terminal:",
           "k1": "Claude Code, en una terminal. Agrega AI Momentum Studio para todas las carpetas de esta computadora:",
           "o3": "Luego empieza un chat nuevo y escribe: <b>Soy nuevo aquí. Ayúdame a empezar.</b>",
           "good_h": "Bueno saberlo",
           "good1": "Tu enlace es solo tuyo. No lo publiques ni compartas tu pantalla mientras se ve. Si alguien más lo vio, pide uno nuevo en la "
                    "página de registro: un enlace nuevo desactiva el anterior.",
           "good2": '¿Todavía no tienes enlace? <a href="/join?lang=es">Obtén tu enlace aquí</a>.', "selectit": "Selecciona la barra de direcciones y cópiala"},
}

LINK_TEMPLATE = """<!doctype html><html lang="[[lang]]"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>[[title]]</title>""" + STYLE + TOUCH + """</head><body><main>
<div class="langs">[[switch]]</div>
<h1>[[h1]]</h1>
<p class="lede">[[lede]]</p><p class="msg wait phone">[[phone]]</p>
<div class="card haskey" id="copycard"><h2 style="margin-top:0">[[copy_h]]</h2><p>[[copy_p]]</p>
<button type="button" id="copylink">[[copy_btn]]</button><p class="small">[[copy_alt]]</p></div>
<div class="card"><h2 style="margin-top:0">[[c_h]]</h2><p class="small">[[c_sub]]</p><ol><li>[[c1]]</li><li>[[c2]]</li><li>[[c3]]</li><li>[[c4]]</li><li>[[c5]]</li><li>[[c6]]</li></ol></div>
<div class="card haskey"><h2 style="margin-top:0">[[o_h]]</h2><p>[[x1]]</p><div class="code"><code id="cx"></code><button type="button" data-copy="cx">[[copy]]</button></div>
<p>[[k1]]</p><div class="code"><code id="cc"></code><button type="button" data-copy="cc">[[copy]]</button></div><p>[[o3]]</p></div>
<div class="card"><h2 style="margin-top:0">[[good_h]]</h2>
<p>[[good1]]</p>
<p class="small">[[good2]]</p><p class="small" id="help">[[help]]</p></div>
<script>
const T=[[js]];const $=id=>document.getElementById(id);
const parts=location.pathname.split('/').filter(Boolean),key=parts[0]==='mcp'&&parts[1]?parts[1]:'',link=location.origin+'/mcp/'+key;
if(key){$('cx').textContent='codex mcp add studio --url "'+link+'"';$('cc').textContent='claude mcp add --transport http --scope user studio '+location.origin+'/mcp --header "Authorization: Bearer '+key+'"';}
else{document.querySelectorAll('.haskey').forEach(e=>{e.hidden=true;});}
$('copylink').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(link);$('copylink').textContent=T.copied;}catch(e){$('copylink').textContent=T.selectit;}});
document.addEventListener('click',async e=>{const b=e.target.closest('[data-copy]');if(!b)return;try{await navigator.clipboard.writeText($(b.dataset.copy).textContent);b.textContent=T.copied;}catch(err){}});
</script></main></body></html>"""


def link_page(lang="en"):
    """What a builder sees when they open their link in a browser. The same for every key: the page never names one,
    and the copy button reads the link from the address bar, so nothing about any builder is revealed."""
    lang = "es" if lang == "es" else "en"
    words = {**STEPS[lang], **LINK_WORDS[lang], "help": help_html(lang),
             "js": json.dumps({"copied": STEPS[lang]["copied"], "selectit": LINK_WORDS[lang]["selectit"]}, ensure_ascii=False)}
    return _fill(LINK_TEMPLATE, words)


LINK_PAGE = link_page("en")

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

ADMIN_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Momentum Studio: approvals</title>""" + STYLE + """</head><body><main style="max-width:900px">
<h1>AI Momentum Studio approvals</h1><p class="lede" id="state">Enter your admin key.</p><p class="small"><a href="/admin/dashboard">Owner dashboard: who is using it, and who has gone quiet</a></p>
<div class="card" id="login"><label for="k">Admin key</label><input id="k" type="password" autocomplete="off"><button id="go" type="button">Open</button></div>
<div class="card" id="sent" hidden><h2 style="margin-top:0">Link to send to <span id="sendwho"></span></h2><div class="link" id="sendlink"></div><button class="ghost" id="sendcopy" type="button">Copy link</button> <a class="ghost" id="sendmail" href="#" style="display:inline-block;text-decoration:none">Email it to them</a><p class="small">This link is shown once. If you leave or refresh this page before copying it, make a new one.</p></div>
<div class="card" id="reqs" hidden><h2 style="margin-top:0">Waiting for approval</h2><div id="pending"></div><h2>Decided</h2><div id="done"></div></div>
<div class="card" id="mems" hidden><h2 style="margin-top:0">Signed up</h2><div id="builders"></div></div>
<div class="card" id="pay" hidden><h2 style="margin-top:0">Payments</h2><p class="small" id="paymode"></p><div id="paymembers"></div><h2>Needs a look</h2><div id="payreview"></div><div id="upg" hidden><h2>Upgrades bought after the first order</h2><p class="small">Each one pays for it every year until they cancel. Give them access to it by hand, and take it away when it says ended.</p><div id="upgrades"></div></div><div id="ofr" hidden><h2>The offers after the first order</h2><div id="offers"></div></div></div>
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
const U=j.upgrades||[];$('upg').hidden=!U.length;$('upgrades').innerHTML=U.length?'<table>'+U.map(u=>'<tr><td><b>'+esc(u.email)+'</b><br><span class="small">'+esc(u.name)+'</span></td><td class="small">'+esc((u.at||'').slice(0,16).replace('T',' '))+'<br>'+esc(u.via)+'</td><td class="small">'+(u.ended?'ended '+esc(u.ended.slice(0,10)):'active')+(u.told?'':'<br>message to you still waiting')+(u.computer===true?'<br><b>Computer promised</b>':u.computer==='back'?'<br>Computer given back by you':u.computer===false?'<br>No computer'+(u.missed?'. The last one was set aside for someone else at that moment':''):'')+'</td><td>'+(u.computer==null?'':u.computer===true?pb({action:'computer',key:u.key,on:false,email:u.email},'Free this computer'):pb({action:'computer',key:u.key,on:true,email:u.email},'Give them a computer'))+'</td></tr>').join('')+'</table>':'';
const O=j.offers||[];$('ofr').hidden=!O.length;$('offers').innerHTML=O.length?'<table>'+O.map(o=>'<tr><td><b>'+esc(o.offer)+'</b></td><td class="small">'+(o.on?'on':'not shown: '+esc(o.why))+(o.computers?'<br><b>'+o.computers.left+' of '+o.computers.start+' computers left</b>. Promised: '+o.computers.promised+'. Set aside for someone paying now: '+o.computers.held+'.':'')+(o.videos?'<br>'+Object.entries(o.videos).map(([n,y])=>esc(n)+'.mp4: '+(y?'there':'not there')).join('<br>'):'')+'</td></tr>').join('')+'</table>':'';
$('paymembers').innerHTML=j.builders.length?'<table>'+j.builders.map(m=>'<tr><td><b>'+esc(m.email)+'</b><br><span class="small">'+(m.manual?'Manual: payments ignored':'Payments say: '+esc(m.payments_say))+(m.delivery==='waiting'?'<br><b>New buyer: link not sent yet. Use Email a new link.</b>':m.delivery==='sent'?'<br>New buyer: link emailed':m.delivery==='shown'?'<br>New buyer: link shown after payment':'')+'</span></td><td class="small">paid through '+esc(m.paid_through||'-')+(m.reason?'<br>'+esc(m.reason):'')+(m.file?'<br>Studio File set up '+esc(m.file.slice(0,10)):'')+(m.failed_at?'<br>last failed '+esc(m.failed_at.slice(0,10)):'')+'</td><td>'+pb({action:'manual',email:m.email,on:!m.manual},m.manual?'Follow payments':'Mark Manual')+pb({action:'resend',email:m.email},'Email a new link')+(m.file?pb({action:'new_file',email:m.email},'Allow a new file'):'')+'</td></tr>').join('')+'</table>':'<p class="small">No payments recorded yet.</p>';
$('payreview').innerHTML=j.review.length?'<table>'+j.review.map(r=>'<tr><td><b>'+esc(r.email||'no email')+'</b><br><span class="small">'+esc(r.note)+'</span></td><td class="small">'+esc((r.at||'').slice(0,16).replace('T',' '))+'<br>'+esc(r.type)+'</td><td>'+(r.customer?pb({action:'link',customer:r.customer},'Link to builder'):'')+pb({action:'dismiss',event:r.event},'Dismiss')+'</td></tr>').join('')+'</table>':'<p class="small">Nothing to look at.</p>';}
document.addEventListener('click',async e=>{const t=e.target;if(!t.dataset||!t.dataset.pay)return;const o=JSON.parse(t.dataset.pay);
if(o.action==='link'){const em=prompt('Builder email for this Stripe customer:');if(!em)return;o.email=em;}
if(o.action==='new_file'&&!confirm('Allow '+o.email+' to start a new Studio File? Their current file will stop working with AI Momentum Studio. Do this only when they have asked, for a different business or a lost file.'))return;
if(o.action==='computer'&&!confirm(o.on?'Give '+o.email+' one of the computers? One less is left for the page.':'Free the computer promised to '+o.email+'? The page will promise it to the next buyer. Do this only when it is really not going to them.'))return;
if(o.action==='resend'&&!confirm('Email a new link to '+o.email+'? Their old link will stop working.'))return;
const r=await fetch('/admin/billing',{method:'POST',headers:{'Authorization':'Bearer '+KEY,'Content-Type':'application/json'},body:JSON.stringify(o)});
if(o.action==='resend'){const j=await r.json();alert(j.message||j.error||'That did not work. Try again.');}loadPay();});
document.addEventListener('click',async e=>{const t=e.target;if(!t.dataset||!t.dataset.d)return;if(t.dataset.d!=='approve'&&!confirm(t.textContent+' for '+t.dataset.e+'?'))return;
const [s,j]=await api('POST',{email:t.dataset.e,decision:t.dataset.d});if(j.key){$('sendlink').textContent=location.origin+'/mcp/'+j.key;$('sendwho').textContent=t.dataset.e;$('sendmail').href=mail(t.dataset.e,t.dataset.n||'',location.origin+'/mcp/'+j.key);$('sent').hidden=false;$('sent').scrollIntoView({behavior:'smooth',block:'center'});}else if(s!==200){alert(j.error||'That did not work. Try again.');}load();});
$('sendcopy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText($('sendlink').textContent);$('sendcopy').textContent='Copied';}catch(e){$('sendcopy').textContent='Select the link and copy it';}});
$('go').addEventListener('click',()=>{KEY=$('k').value.trim();load();});if(KEY)load();
</script></main></body></html>"""
