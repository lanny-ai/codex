#!/usr/bin/env python3
"""AI Momentum Studio access that follows payment. Standard library only.

Stripe sends payment events to POST /webhooks/stripe. Every AI Momentum Studio payment passes through the one Stripe
account, whichever tool took it: Stripe subscriptions (made in Stripe or by GoHighLevel) arrive as invoices, and
Keap's own recurring charges arrive as plain charges named "Purchase of The AI Momentum Studio via Keap".

The rule is small. A payment moves the builder's paid-through date forward. A cancellation, refund or dispute
stops access at once. A failed payment changes nothing by itself: Stripe and Keap retry, and the existing grace
period (grace_days, 7 by default) ends access that many days after the paid-through date if no retry succeeds.

Settings (host variables, read each time so a change applies at once):
    STRIPE_WEBHOOK_SECRET       the endpoint's signing secret (whsec_...). Without it the webhook answers 503.
    BUILDROOM_BILLING_MODE      observe (default): record what payments say, change no one's access.
                                enforce: payments decide access. off: events are acknowledged and ignored.
    BUILDROOM_STRIPE_PRODUCTS   comma-separated Stripe product IDs that are AI Momentum Studio (subscriptions, invoices).
    BUILDROOM_CHARGE_MATCH      a pattern matched against a charge's description, for payments taken outside
                                Stripe Billing (Keap). Default: AI Momentum Studio
    BUILDROOM_ANNUAL_MIN_CENTS  a matched one-off charge of at least this many cents buys a year; less buys a
                                month. Default 99700.
    BUILDROOM_BILLING_URL       optional link shown to a builder whose access stopped for payment.
    BUILDROOM_BILLING_PROVISION on: a first payment from someone who is not on the builder list creates their
                                access and gives them their personal link (see "New buyers" below). Enforce
                                mode only. Default off: such a payment waits under "Needs a look".
    BUILDROOM_CHECKOUT_SKUS     for payments taken by a Stripe payment link or Checkout: the offer_sku in the
                                build's metadata and the days it buys, e.g. studio_month:31,studio_annual:365
    BUILDROOM_WELCOME_HOOK_URL  optional https address. When a new buyer's access is made, the connector posts
                                {email, name, link, start_url} to it, so a mail tool can send the link.
    GHL_TOKEN, GHL_LOCATION_ID  a GoHighLevel private integration token (contacts.write and
                                conversations/message.write) and the sub-account it belongs to. With both set,
                                the connector emails a new buyer their link itself, through GoHighLevel.
    BUILDROOM_WELCOME_FROM      optional sender address for that email. Default: the sub-account's own.
    BUILDROOM_PUBLIC_URL        the connector's public address, used in links it hands out. Default: the
                                address Stripe reached it on.
    STRIPE_API_KEY              optional restricted key with read access to customers and charges. Used only to
                                look up an email or a disputed charge an event does not carry, and by `sync`.
    BUILDROOM_DATA_DIR          billing.json is kept here, next to signups.json.
    BUILDROOM_EVENT_FILE_URL    the event app's page where a buyer collects the file they made there (https). Off without it.
    BUILDROOM_UPGRADE           on: a buyer of one of the offers named in upgrade.json is shown the upgrade in
                                upgrade.json before their welcome page (see "The upgrade offer" below). Needs
                                STRIPE_API_KEY with write access to PaymentIntents, Checkout Builds and
                                Subscriptions. Default off.

billing.json holds emails, Stripe customer IDs, dates and event types. Never card details or amounts beyond
what an event says, and never a builder's key.

New buyers (BUILDROOM_BILLING_PROVISION=on). The buyer gets their link in one of two ways, and both can be on:
  1. By email: the connector sends it through GoHighLevel (GHL_TOKEN), or hands it to the welcome hook.
  2. On the page they land on after paying: point the payment link's "after payment" address at
     /welcome?session_id={CHECKOUT_SESSION_ID}. The page shows the link once the paid session has arrived
     here from Stripe. Only a fingerprint of the session ID is kept.
A key is shown or sent once and never stored. Making a new one stops the old one.

The upgrade offer (BUILDROOM_UPGRADE=on). upgrade.json, beside this file, holds the offer: its name, its price
in cents, which offers it follows (offer_sku) and for how many hours. The page a buyer lands on after paying first
shows the upgrade (/upgrade). One click charges the card the buyer just used, through Stripe, with no second
checkout. Stripe keeps that card on the subscription the buyer started. When the bank asks the buyer to confirm, or
there is no card to use, the buyer goes to a Stripe Checkout page for the same price instead. Paid upgrades are
listed for the owner, who gives access to the upgraded program by hand. With "end_trial" in upgrade.json, the
trial the buyer came from is set to end without charging them (cancel at period end); they keep it until then.

One business per subscription (BUILDROOM_ONE_FILE=on):
    Each builder's Studio File carries a File ID that this server makes once (the studio_file_id tool) and
    checks every time a build starts. A build started without it, or with another file's ID, is refused. Only
    the ID's fingerprint is kept after FILE_ID_DAYS; nothing from inside the file is ever sent here. A builder who
    starts a different business writes to support, and the owner page allows them one new file ("Allow a new
    file"). It is a limit for ordinary use, not a lock: the file is the builder's own text and can be copied.
    BUILDROOM_SUPPORT_EMAIL     optional address the refusals give for that request.

One-off check against Stripe (prints what it would change; writes only with --apply):
    STRIPE_API_KEY=rk_live_... python3 billing.py sync --builders builders.json --data-dir /data [--apply]
"""
import argparse, hashlib, hmac, json, os, re, secrets, sys, threading, time, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

MODES = ("off", "observe", "enforce")
TOLERANCE = 300  # seconds a signed event may be old
KEEP_SEEN, KEEP_LOG, KEEP_REVIEW = 5000, 500, 200
LAPSING_SUB_STATUSES = ("unpaid", "canceled", "incomplete_expired")
FILE_ID = re.compile(r"sf_[0-9a-f]{24}")
FILE_ID_DAYS = 7  # how long a new File ID can be read again, in case the first build stopped before the file was saved


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def day(ts):
    return datetime.fromtimestamp(int(ts), timezone.utc).date()


def norm(email):
    return (email or "").strip().lower()


def mode():
    m = os.environ.get("BUILDROOM_BILLING_MODE", "observe").strip().lower()
    return m if m in MODES else "observe"


def products():
    return {p.strip() for p in os.environ.get("BUILDROOM_STRIPE_PRODUCTS", "").split(",") if p.strip()}


def charge_pattern():
    try:
        return re.compile(os.environ.get("BUILDROOM_CHARGE_MATCH") or r"\bThe AI Momentum Studio\b", re.I)
    except re.error:
        return re.compile(r"\bThe AI Momentum Studio\b", re.I)


def one_file_on():
    return os.environ.get("BUILDROOM_ONE_FILE", "").strip().lower() == "on"


def support_line():
    """Who a builder writes to. The address is a host setting, never in the code."""
    addr = os.environ.get("BUILDROOM_SUPPORT_EMAIL", "").strip()
    return f"email {addr}" if re.fullmatch(r"[^@\s<>\"']+@[^@\s<>\"']+\.[A-Za-z]{2,}", addr) else "contact the AI Momentum Studio team"


def file_hash(file_id):
    return hashlib.sha256(("file:" + file_id).encode()).hexdigest()


def provision_on():
    return os.environ.get("BUILDROOM_BILLING_PROVISION", "").strip().lower() in ("on", "1", "true", "yes")


def checkout_skus():
    """{offer_sku: days it buys} from BUILDROOM_CHECKOUT_SKUS."""
    out = {}
    for part in os.environ.get("BUILDROOM_CHECKOUT_SKUS", "").split(","):
        sku, _, days = part.strip().partition(":")
        if sku and days.strip().isdigit() and int(days) > 0:
            out[sku.strip()] = int(days)
    return out


def public_url(origin=None):
    return (os.environ.get("BUILDROOM_PUBLIC_URL", "").strip() or origin or "").rstrip("/")


def session_hash(session_id):
    return hashlib.sha256(str(session_id).strip().encode()).hexdigest()


# -- a buyer's file from the live event. The event app keeps the file and lets them in on their own device, or with their email
# and code. What it cannot know is who has paid. So this server signs a pass for a paid purchase: an end time and a fingerprint,
# no name, no email, nothing from the payment. The event app hands the pass back here and asks if it is good (Billing.pass_check).
# The key is this server's own: it makes one the first time it needs it, keeps it beside billing.json, and never gives it out.
FILE_PASS_DAYS = 7
# The 60 free GoHighLevel days are for people who paid by the end of January 10, 2027, Pacific time. Orders stay open after it.
GHL_OFFER_END = datetime(2027, 1, 11, 8, tzinfo=timezone.utc)


def file_on():
    url = os.environ.get("BUILDROOM_EVENT_FILE_URL", "").strip()
    return url.startswith("https://") and not re.search(r"[\s\"'<>#]", url) and bool(os.environ.get("BUILDROOM_DATA_DIR"))


def file_key():
    path = Path(os.environ["BUILDROOM_DATA_DIR"]) / "event-file.key"
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        fresh = path.with_name(f"event-file.{secrets.token_hex(6)}")
        with os.fdopen(os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            f.write(secrets.token_bytes(32))
        try:
            os.link(fresh, path)  # two buyers at once: the first key stands, whole, and both use it
        except FileExistsError:
            pass
        finally:
            fresh.unlink()
    return path.read_bytes()


def file_mark(claim):
    """A purchase's fingerprint, from the hash its claim is kept under."""
    return hashlib.sha256(("event-file " + claim).encode()).hexdigest()[:32]


def file_sign(body):
    return hmac.new(file_key(), ("event-file." + body).encode(), "sha256").hexdigest()


def file_link(session_id):
    """The event app's address with this purchase's pass behind the #, where a browser never sends it to a server. None when off."""
    if not (file_on() and isinstance(session_id, str) and session_id.startswith("cs_")):
        return None
    body = f"1.{int(time.time()) + FILE_PASS_DAYS * 86400}.{file_mark(session_hash(session_id))}"
    return os.environ["BUILDROOM_EVENT_FILE_URL"].strip() + "#" + body + "." + file_sign(body)


def post_hook(url, payload):
    """Hand a new buyer's link to the welcome hook. True when it answered 2xx. https only."""
    if not url.lower().startswith("https://"):
        return False
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "connector-welcome/1"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return 200 <= r.status < 300
    except Exception:
        return False


GHL_API = "https://services.leadconnectorhq.com"


def welcome_email(link, start_url):
    """(subject, html) of the email a new buyer gets. It greets nobody by name: the name on a card is
    often not the buyer's."""
    esc = lambda t: str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    steps = ["Open Claude, then Customize, then Connectors. On some versions it is Settings, then Connectors.",
             "Choose Add custom connector.",
             "Name it AI Momentum Studio and paste the link above. Paste it into Claude, not into your web browser.",
             "If Claude asks how to sign in, choose No sign in. Then press Add or Connect, and allow it when Claude asks.",
             "Start a new chat, open the tools menu under the message box, and switch AI Momentum Studio on.",
             "Type: I'm new here. Help me get started."]
    html = ("<p>Hi,</p><p>Thank you for your payment. Your AI Momentum Studio access is ready.</p>"
            "<p>Here is your personal link:</p>"
            f'<p style="font-family:monospace;word-break:break-all">{esc(link)}</p>'
            "<p>To set it up in Claude (the desktop app or claude.ai, on a paid Claude plan):</p><ol>"
            + "".join(f"<li>{esc(x)}</li>" for x in steps) + "</ol>"
            f'<p>The same steps with more detail, including Claude Code and Codex: <a href="{esc(start_url)}">{esc(start_url)}</a>. '
            "You already have your link, so you can skip the first step on that page.</p>"
            "<p>This link is yours alone, so please keep it private. If anything does not work, reply to this email.</p>")
    return "Your AI Momentum Studio link", html


def ghl_call(path, body, token, version):
    """POST to GoHighLevel. Returns (status, parsed body or {})."""
    req = urllib.request.Request(GHL_API + path, data=json.dumps(body).encode(), method="POST", headers={
        "Authorization": "Bearer " + token, "Version": version, "Accept": "application/json", "Content-Type": "application/json",
        "User-Agent": "connector-welcome/1"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}
    except Exception:
        return 0, {}


def ghl_send(email, link, start_url, call=ghl_call):
    """Email a new buyer their link through GoHighLevel. Returns (sent, why not). The contact is found or made
    by email; its tags are never touched. Nothing here is logged with the link in it."""
    token, loc = os.environ.get("GHL_TOKEN", "").strip(), os.environ.get("GHL_LOCATION_ID", "").strip()
    if not (token and loc):
        return False, "GoHighLevel is not set up"
    st, out = call("/contacts/upsert", {"locationId": loc, "email": email, "source": "payment"}, token, "2021-07-28")
    cid = (out.get("contact") or {}).get("id")
    if st not in (200, 201) or not cid:
        return False, f"the contact could not be found or made (status {st})"
    subject, html = welcome_email(link, start_url)
    msg = {"type": "Email", "contactId": cid, "subject": subject, "html": html}
    sender = os.environ.get("BUILDROOM_WELCOME_FROM", "").strip()
    if sender:
        msg["emailFrom"] = sender
    st, out = call("/conversations/messages", msg, token, "2021-04-15")
    if st in (400, 422):  # the newer API version wants a status on every message
        st, out = call("/conversations/messages", {**msg, "status": "pending"}, token, "v3")
    if st not in (200, 201):
        return False, f"the email was refused (status {st})"
    return True, None


def buyer(event):
    """(name, checkout session id) an event carries about the person paying, for a new buyer's welcome."""
    obj = (event.get("data") or {}).get("object") or {}
    if str(event.get("type", "")).startswith("checkout.session."):
        return ((obj.get("customer_details") or {}).get("name") or "").strip()[:80], obj.get("id")
    return (obj.get("customer_name") or (obj.get("billing_details") or {}).get("name") or "").strip()[:80], None


EMAIL_OK = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,24}$")
CLAIM_DAYS = 30


def annual_min():
    try:
        return int(os.environ.get("BUILDROOM_ANNUAL_MIN_CENTS", "99700"))
    except ValueError:
        return 99700


def verify(payload, header, secret, now=None):
    """Stripe's signature check: header 't=...,v1=...'; HMAC-SHA256 of '<t>.<raw body>' with the signing secret."""
    if not (payload and header and secret):
        return False
    parts = [p.split("=", 1) for p in header.split(",") if "=" in p]
    try:
        t = int(next(v for k, v in parts if k.strip() == "t"))
    except (StopIteration, ValueError):
        return False
    if abs((now or time.time()) - t) > TOLERANCE:
        return False
    want = hmac.new(secret.encode(), f"{t}.".encode() + payload, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(want, v.strip()) for k, v in parts if k.strip() == "v1")


def sign(payload, secret, t=None):
    """The header Stripe would send. For tests and for checking a setup by hand."""
    t = int(t or time.time())
    return f"t={t},v1=" + hmac.new(secret.encode(), f"{t}.".encode() + payload, hashlib.sha256).hexdigest()


def stripe_get(path, params=None):
    """GET from the Stripe API with STRIPE_API_KEY, or None when no key is set or the call fails."""
    key = os.environ.get("STRIPE_API_KEY", "").strip()
    if not key:
        return None
    url = "https://api.stripe.com/v1/" + path + ("?" + urllib.parse.urlencode(params, doseq=True) if params else "")
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read())
    except Exception:  # a lookup is a nice-to-have; the event still lands in the review list
        return None


def stripe_form(params, prefix=""):
    """Stripe's form encoding of nested parameters: {"metadata": {"a": "b"}} becomes metadata[a]=b."""
    out = []
    for k, v in params.items():
        name = f"{prefix}[{k}]" if prefix else str(k)
        if isinstance(v, dict):
            out += stripe_form(v, name)
        elif isinstance(v, (list, tuple)):
            for i, x in enumerate(v):
                out += stripe_form(x, f"{name}[{i}]") if isinstance(x, dict) else [(f"{name}[{i}]", str(x))]
        elif isinstance(v, bool):
            out.append((name, "true" if v else "false"))
        elif v is not None:
            out.append((name, str(v)))
    return out


def stripe_post(path, params, idempotency=None):
    """POST to the Stripe API with STRIPE_API_KEY. Returns (HTTP status, parsed body); (0, {}) when no key is set or
    Stripe could not be reached. A refusal comes back as Stripe's own error body, so the caller can read its code."""
    key = os.environ.get("STRIPE_API_KEY", "").strip()
    if not key:
        return 0, {}
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/x-www-form-urlencoded"}
    if idempotency:
        headers["Idempotency-Key"] = idempotency
    req = urllib.request.Request("https://api.stripe.com/v1/" + path, data=urllib.parse.urlencode(stripe_form(params)).encode(),
                                 method="POST", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except ValueError:
            return e.code, {}
    except Exception:
        return 0, {}


UPGRADE_FILE = Path(__file__).resolve().parent / "upgrade.json"


def upgrade_offer(path=None):
    """The upgrade in upgrade.json, or None when it is switched off, not set up, or not complete."""
    if os.environ.get("BUILDROOM_UPGRADE", "").strip().lower() not in ("on", "1", "true", "yes"):
        return None
    if not os.environ.get("STRIPE_API_KEY", "").strip():
        return None
    try:
        c = json.loads(Path(path or UPGRADE_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    ok = (isinstance(c, dict) and isinstance(c.get("name"), str) and c["name"].strip() and isinstance(c.get("cents"), int)
          and c["cents"] > 0 and isinstance(c.get("after"), list) and c["after"] and isinstance(c.get("offer_sku"), str)
          and re.fullmatch(r"[a-z0-9_]{1,40}", c["offer_sku"]) and isinstance(c.get("hours", 72), int))
    if not ok:
        return None
    return {"name": c["name"].strip()[:120], "cents": c["cents"], "currency": str(c.get("currency") or "usd").lower()[:3],
            "after": [str(x) for x in c["after"]], "offer_sku": c["offer_sku"], "hours": max(1, int(c.get("hours", 72))),
            "end_trial": c.get("end_trial") is True, "price_rise_until": c.get("price_rise_until")}


def card_words(pm):
    """'Mastercard ending 1078' for a saved card, or None when the payment method is not a card."""
    card = (pm or {}).get("card") if isinstance(pm, dict) else None
    if not card or not card.get("last4"):
        return None
    brand = {"amex": "American Express", "mastercard": "Mastercard", "visa": "Visa", "discover": "Discover",
             "diners": "Diners Club", "jcb": "JCB", "unionpay": "UnionPay"}.get(card.get("brand"), "Card")
    return f"{brand} ending {card['last4']}"


def query_param(path, name):
    """One value from a request path's query string, or None."""
    vals = urllib.parse.parse_qs(path.split("?", 1)[1] if "?" in path else "").get(name)
    return vals[0] if vals else None


def mask_email(email):
    return (email[:2] + "***" + email[email.index("@"):]) if email and "@" in email else ""


def line_product(line):
    return ((line.get("price") or {}).get("product") or ((line.get("pricing") or {}).get("price_details") or {}).get("product")
            or (line.get("plan") or {}).get("product"))


class Billing:
    """billing.json: what payments say about each builder, and the switches the host controls."""

    def __init__(self, data_dir, member_emails, fetch=stripe_get, issue=None, send=post_hook, mail=ghl_send, post=stripe_post):
        self.path = Path(data_dir) / "billing.json" if data_dir else None
        self.member_emails = member_emails  # callable: every email on the host list or signed up
        self.fetch = fetch
        self.issue = issue  # callable (email, name) -> a new personal key; set by the server. None: no new buyers.
        self.send = send    # callable (url, payload) -> bool: the welcome hook
        self.mail = mail    # callable (email, link, start_url) -> (sent, why not): the email through GoHighLevel
        self.post = post    # callable (path, params, idempotency key) -> (status, body): writes to Stripe, for the upgrade
        self.lock = threading.Lock()
        self._mem = None

    # -- storage
    @staticmethod
    def empty():
        return {"builders": {}, "customers": {}, "manual": [], "review": [], "seen": [], "log": [], "claims": {}, "files": {}, "upgrades": {}}

    def load(self):
        if not self.path:
            return self._mem if self._mem is not None else self.empty()
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return self.empty()
        for k, v in self.empty().items():
            d.setdefault(k, v)
        return d

    def save(self, d):
        d["seen"], d["log"], d["review"] = d["seen"][-KEEP_SEEN:], d["log"][-KEEP_LOG:], d["review"][-KEEP_REVIEW:]
        if not self.path:
            self._mem = d
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(d, indent=1), encoding="utf-8")
        tmp.replace(self.path)

    # -- what the access check asks
    def overlay(self, builder):
        """The builder as payments see them, in enforce mode only. Returns (builder, decided_by_payment)."""
        if mode() != "enforce" or not builder:
            return builder, False
        email = norm(builder.get("email"))
        d = self.load()
        rec = d["builders"].get(email)
        if not rec or email in d["manual"]:
            return builder, False
        out = dict(builder)
        out["status"] = rec.get("status", builder.get("status"))
        if rec.get("paid_through"):
            out["current_until"] = rec["paid_through"]
        return out, True

    # -- reading an event
    def interpret(self, event):
        """Turn one Stripe event into (change, email, customer, note). change is None, ("pay", date),
        ("failed", None), ("lapse", reason) or ("review", None)."""
        typ = event.get("type", "")
        obj = (event.get("data") or {}).get("object") or {}
        cust = obj.get("customer") if isinstance(obj.get("customer"), str) else (obj.get("customer") or {}).get("id")
        brp = products()

        if typ in ("invoice.paid", "invoice.payment_succeeded", "invoice.payment_failed"):
            lines = [l for l in ((obj.get("lines") or {}).get("data") or []) if line_product(l) in brp]
            if not lines:
                return None, None, cust, None
            email = obj.get("customer_email")
            if typ == "invoice.payment_failed":
                return ("failed", None), email, cust, "invoice payment failed"
            ends = [int((l.get("period") or {}).get("end") or 0) for l in lines]
            return ("pay", day(max(ends)) if max(ends) else day(event.get("created") or time.time()) + timedelta(days=31)), email, cust, "invoice paid"

        if typ in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
            days = checkout_skus().get((obj.get("metadata") or {}).get("offer_sku"))
            if not days or obj.get("payment_status") != "paid":
                return None, None, cust, None
            email = (obj.get("customer_details") or {}).get("email") or obj.get("customer_email")
            return ("pay", day(event.get("created") or time.time()) + timedelta(days=days)), email, cust, f"checkout paid ({days} days)"

        if typ in ("customer.subscription.updated", "customer.subscription.deleted"):
            items = ((obj.get("items") or {}).get("data") or [])
            if not any(((i.get("price") or {}).get("product") or (i.get("plan") or {}).get("product")) in brp for i in items):
                return None, None, cust, None
            st = obj.get("status")
            if typ == "customer.subscription.deleted" or st in LAPSING_SUB_STATUSES:
                return ("lapse", "subscription " + ("cancelled" if st == "canceled" or typ.endswith("deleted") else st)), None, cust, None
            if st == "past_due":
                return ("failed", None), None, cust, "subscription past due"
            return None, None, cust, None

        if typ in ("charge.succeeded", "charge.failed", "charge.refunded"):
            email = (obj.get("billing_details") or {}).get("email") or obj.get("receipt_email")
            matched = bool(charge_pattern().search(obj.get("description") or ""))
            if typ == "charge.refunded":
                if matched and obj.get("refunded"):
                    return ("lapse", "refunded"), email, cust, None
                if matched:
                    return ("review", None), email, cust, "partial refund of an AI Momentum Studio charge"
                return ("review-if-builder", None), email, cust, "refund on a customer who pays for AI Momentum Studio"
            if not matched:
                return None, None, cust, None
            if typ == "charge.failed":
                return ("failed", None), email, cust, "charge failed"
            term = 365 if int(obj.get("amount") or 0) >= annual_min() else 31
            return ("pay", day(obj.get("created") or event.get("created") or time.time()) + timedelta(days=term)), email, cust, f"charge paid ({term} days)"

        if typ == "charge.dispute.created":
            ch = obj.get("charge")
            ch = ch if isinstance(ch, dict) else (self.fetch(f"charges/{ch}") if ch else None)
            if ch:
                email = (ch.get("billing_details") or {}).get("email") or ch.get("receipt_email")
                cust = ch.get("customer") if isinstance(ch.get("customer"), str) else cust
                if charge_pattern().search(ch.get("description") or ""):
                    return ("lapse", "disputed"), email, cust, None
                return ("review-if-builder", None), email, cust, "dispute on a customer who pays for AI Momentum Studio"
            return ("review", None), None, None, "dispute opened; set STRIPE_API_KEY to see which charge"
        return None, None, cust, None

    def resolve(self, d, email, cust):
        """The builder's email for an event: the event's own email, a customer linked by hand or by an earlier
        payment, or (with STRIPE_API_KEY) the customer's email in Stripe."""
        builders = {norm(e) for e in self.member_emails()}
        if cust and d["customers"].get(cust) in builders:
            return d["customers"][cust]
        e = norm(email)
        if e in builders:
            return e
        if cust:
            c = self.fetch(f"customers/{cust}")
            ce = norm((c or {}).get("email"))
            if ce in builders:
                return ce
            e = e or ce
        return e or None

    # -- the webhook
    def handle(self, event, origin=None):
        """Record one verified event. Returns a short outcome for the log and the HTTP reply."""
        eid, typ = event.get("id"), event.get("type")
        m = mode()
        if m == "off":
            return {"outcome": "off"}
        change, email, cust, note = self.interpret(event)
        if change is None:
            return {"outcome": "ignored", "type": typ}
        created = int(event.get("created") or time.time())
        with self.lock:
            d = self.load()
            if eid and eid in d["seen"]:
                return {"outcome": "duplicate"}
            if eid:
                d["seen"].append(eid)
            who = self.resolve(d, email, cust)
            builders = {norm(e) for e in self.member_emails()}
            kind = change[0]
            if kind == "review-if-builder":
                if who not in builders or who not in d["builders"]:
                    self.save(d)
                    return {"outcome": "ignored", "type": typ}
                kind = "review"
            welcome = None
            name, build = buyer(event)
            if build and who and kind == "pay":  # the page a buyer lands on after paying asks for this
                d["claims"][session_hash(build)] = {"email": who, "at": now_iso(), "paid": created}
            if (kind == "pay" and who not in builders and m == "enforce" and provision_on() and self.issue
                    and who and EMAIL_OK.match(who) and who not in d["manual"]):
                key = self.issue(who, name)
                builders = builders | {who}
                d["builders"].setdefault(who, {}).update({"provisioned": now_iso(), "delivery": "waiting"})
                welcome = (who, name, key)
            if kind == "review" or who not in builders:
                d["review"].append({"at": now_iso(), "type": typ, "event": eid, "customer": cust, "email": who,
                                    "note": note if kind == "review" else "AI Momentum Studio payment from someone not on the builder list"})
                self.save(d)
                return {"outcome": "review", "type": typ}
            rec = d["builders"].setdefault(who, {})
            if cust:
                rec["customer"] = cust
                d["customers"].setdefault(cust, who)
            stale = created < int(rec.get("event_created") or 0)
            before = (rec.get("status"), rec.get("paid_through"))
            if kind == "pay":
                new = change[1].isoformat()
                rec["paid_through"] = max(new, rec.get("paid_through") or new)
                if not stale:
                    rec["status"] = "active"
                    rec.pop("reason", None)
                    rec.pop("failed_at", None)
            elif kind == "lapse" and not stale:
                rec["status"], rec["reason"] = "lapsed", change[1]
            elif kind == "failed":
                rec["failed_at"] = now_iso()
                rec.setdefault("status", "active")
            if not stale:
                rec["event_created"] = created
            rec["last"], rec["updated"] = typ, now_iso()
            entry = {"at": now_iso(), "email": who, "type": typ, "change": kind, "mode": m, "stale": stale,
                     "before": before, "after": (rec.get("status"), rec.get("paid_through"))}
            if welcome:
                entry["new_buyer"] = True
            d["log"].append(entry)
            d["claims"] = {h: c for h, c in d["claims"].items()
                           if (datetime.now(timezone.utc) - datetime.fromisoformat(c["at"])).days <= CLAIM_DAYS}
            self.save(d)
            print("billing " + json.dumps(entry), flush=True)
        if welcome:  # outside the lock: the hook is a network call, and Stripe must get its answer
            threading.Thread(target=self.welcome, args=(*welcome, origin), daemon=True).start()
        return {"outcome": kind, "type": typ, "stale": stale, **({"new_buyer": True} if welcome else {})}

    # -- new buyers
    def welcome(self, email, name, key, origin=None):
        """Hand a new buyer's link to the welcome hook, and record whether it went. The link is never stored."""
        url, base = os.environ.get("BUILDROOM_WELCOME_HOOK_URL", "").strip(), public_url(origin)
        sent, why = (self.mail(email, f"{base}/mcp/{key}", f"{base}/start") if base else (False, "no public address is set"))
        if not sent and url and base:
            sent = self.send(url, {"event": "access_ready", "email": email, "name": name,
                                   "link": f"{base}/mcp/{key}", "start_url": f"{base}/start"})
        with self.lock:
            d = self.load()
            rec = d["builders"].setdefault(email, {})
            if rec.get("delivery") != "shown":
                rec["delivery"] = "sent" if sent else "waiting"
            self.save(d)
        print("billing " + json.dumps({"at": now_iso(), "email": email, "welcome": "sent" if sent else "not sent",
                                       **({} if sent else {"why": why})}), flush=True)
        return sent

    def resend(self, email, origin=None):
        """The owner sends someone a fresh link by email. The old link stops. Returns (sent, why not)."""
        email = norm(email)
        if not self.issue or email not in {norm(e) for e in self.member_emails()}:
            return False, "no such builder"
        base = public_url(origin)
        if not base:
            return False, "no public address is set"
        if not (os.environ.get("GHL_TOKEN", "").strip() and os.environ.get("GHL_LOCATION_ID", "").strip()):
            return False, "GoHighLevel is not set up"  # checked first: a new key must not be made and then lost
        key = self.issue(email, "")
        sent, why = self.mail(email, f"{base}/mcp/{key}", f"{base}/start")
        with self.lock:
            d = self.load()
            d["builders"].setdefault(email, {})["delivery"] = "sent" if sent else "waiting"
            self.save(d)
        return sent, why

    # -- one business per subscription
    def file_issue(self, email):
        """The builder's File ID, made the first time it is asked for. Returns the ID, or None once it can no longer be
        read here (after FILE_ID_DAYS it lives only in the builder's file)."""
        email = norm(email)
        with self.lock:
            d = self.load()
            f = d["files"].get(email)
            if f:
                fresh = (datetime.now(timezone.utc) - datetime.fromisoformat(f["issued"])).days < FILE_ID_DAYS
                if f.get("id") and not fresh:
                    f.pop("id")
                    self.save(d)
                return f.get("id")
            fid = "sf_" + secrets.token_hex(12)
            d["files"][email] = {"hash": file_hash(fid), "id": fid, "issued": now_iso()}
            self.save(d)
            return fid

    def file_check(self, email, file_id):
        """ok: this is the builder's file. none: no ID has been made yet. bad: not an ID. other: another file's ID."""
        if not isinstance(file_id, str) or not FILE_ID.fullmatch(file_id.strip()):
            return "none" if norm(email) not in self.load()["files"] else "bad"
        with self.lock:
            d = self.load()
            f = d["files"].get(norm(email))
            if not f:
                return "none"
            if not hmac.compare_digest(f["hash"], file_hash(file_id.strip())):
                return "other"
            if not f.get("used"):
                f["used"] = now_iso()
                self.save(d)
            return "ok"

    def claim(self, session_id, replace=False):
        """The page a buyer lands on after paying. Returns (state, key or None, email or None).
        States: unknown (not a paid session we have heard of, yet), stopped (access is not current),
        sent (the link already went out; ask before making a new one), ok (here is the link)."""
        if not (self.issue and provision_on() and mode() == "enforce") or not isinstance(session_id, str) or not session_id.startswith("cs_"):
            return "unknown", None, None
        with self.lock:
            d = self.load()
            c = d["claims"].get(session_hash(session_id))
            if not c:
                return "unknown", None, None
            email = c["email"]
            rec = d["builders"].get(email) or {}
            if rec.get("status") != "active" or email in d["manual"] or email not in {norm(e) for e in self.member_emails()}:
                return "stopped", None, email
            if rec.get("delivery") in ("sent", "shown") and not replace:
                return "sent", None, email
            key = self.issue(email, "")
            rec["delivery"], rec["shown"] = "shown", now_iso()
            d["builders"][email] = rec
            self.save(d)
        print("billing " + json.dumps({"at": now_iso(), "email": email, "welcome": "shown on the welcome page"}), flush=True)
        return "ok", key, email

    def free_days(self, session_id):
        """True when this purchase was paid in time for the 60 free GoHighLevel days."""
        c = self.load()["claims"].get(session_hash(session_id)) if isinstance(session_id, str) else None
        return bool(c and c.get("paid")) and int(c["paid"]) < GHL_OFFER_END.timestamp()

    def pass_check(self, text):
        """The event app asks about a pass a buyer brought. Returns (state, fingerprint or None): ok, again (past its end time),
        or no (not one of ours, or the purchase it was made for is not active any more)."""
        m = re.fullmatch(r"(1\.([0-9]{10})\.([0-9a-f]{32}))\.([0-9a-f]{64})", text) if file_on() and isinstance(text, str) and len(text) < 200 else None
        if not m or not hmac.compare_digest(file_sign(m[1]), m[4]):
            return "no", None
        if int(m[2]) < time.time():
            return "again", None
        with self.lock:
            d = self.load()
            email = next((c["email"] for h, c in d["claims"].items() if file_mark(h) == m[3]), None)
            live = email and (d["builders"].get(email) or {}).get("status") == "active" and email not in d["manual"]
        return ("ok", m[3]) if live and email in {norm(e) for e in self.member_emails()} else ("no", None)

    # -- the upgrade offer (BUILDROOM_UPGRADE=on, upgrade.json)
    UPGRADE_REVISIT_MINUTES = 30  # a reload or a slow connection within this time still shows the offer

    def _upgrade_source(self, offer, session_id):
        """The paid Checkout session a buyer came from, if it may be shown the upgrade. Returns (state, the Checkout session)."""
        if not isinstance(session_id, str) or not re.fullmatch(r"cs_(live|test)_[A-Za-z0-9]{10,200}", session_id):
            return "unknown", None
        s = self.fetch(f"checkout/sessions/{session_id}", {"expand[]": ["subscription.default_payment_method"]})
        if not s or s.get("payment_status") != "paid" or s.get("status") != "complete":
            return "unknown", None
        if (s.get("metadata") or {}).get("offer_sku") not in offer["after"]:
            return "not_offered", None
        if time.time() - int(s.get("created") or 0) > offer["hours"] * 3600:
            return "gone", None
        return "ok", s

    @staticmethod
    def _source_email(s):
        return norm((s.get("customer_details") or {}).get("email") or s.get("customer_email"))

    @staticmethod
    def _source_card(s):
        sub = s.get("subscription") if isinstance(s.get("subscription"), dict) else {}
        pm = sub.get("default_payment_method")
        return pm if isinstance(pm, dict) and pm.get("id") else None

    def upgrade_look(self, session_id, paid=None, offer=None):
        """What the upgrade page shows. Returns (state, info). States: off, unknown (not a paid session yet),
        not_offered, gone (already seen, or too long ago: on to the welcome page), offer (show it), done (bought).
        paid is the Checkout session a buyer comes back from after paying on Stripe's page."""
        offer = offer or upgrade_offer()
        if not offer:
            return "off", {}
        state, s = self._upgrade_source(offer, session_id)
        if state != "ok":
            return state, {}
        sh, email = session_hash(session_id), self._source_email(s)
        if paid:
            self._upgrade_return(offer, s, session_id, paid)
        with self.lock:
            d = self.load()
            if sh in d["upgrades"] or any(u.get("email") == email for u in d["upgrades"].values()):
                return "done", {"email": mask_email(email)}
            seen = d.setdefault("upgrade_seen", {})
            first = seen.get(sh)
            if first and (datetime.now(timezone.utc) - datetime.fromisoformat(first)).total_seconds() > self.UPGRADE_REVISIT_MINUTES * 60:
                return "gone", {}
            if not first:  # the offer is shown one time: this visit is it
                seen[sh] = now_iso()
                d["upgrade_seen"] = dict(list(seen.items())[-KEEP_SEEN:])
                self.save(d)
        card = self._source_card(s)
        return "offer", {"card": card_words(card) or "", "cents": offer["cents"], "currency": offer["currency"]}

    def upgrade_decline(self, session_id):
        """The buyer said no thanks: the offer does not come back for this purchase."""
        if not isinstance(session_id, str) or not session_id.startswith("cs_"):
            return
        with self.lock:
            d = self.load()
            d.setdefault("upgrade_seen", {})[session_hash(session_id)] = "2000-01-01T00:00:00+00:00"
            self.save(d)

    def upgrade_buy(self, session_id, base, offer=None):
        """One click: charge the card the buyer just used. Returns (state, info). States as upgrade_look, plus
        paid (done now), checkout (go to info["url"], Stripe's page, because the bank wants the buyer to confirm or
        there is no saved card) and error (nothing was charged; info["message"] says why)."""
        offer = offer or upgrade_offer()
        if not offer:
            return "off", {}
        state, s = self._upgrade_source(offer, session_id)
        if state != "ok":
            return state, {}
        sh, email = session_hash(session_id), self._source_email(s)
        with self.lock:
            d = self.load()
            if sh in d["upgrades"] or any(u.get("email") == email for u in d["upgrades"].values()):
                return "done", {"email": mask_email(email)}
            seen = d.get("upgrade_seen", {}).get(sh)
            if seen and (datetime.now(timezone.utc) - datetime.fromisoformat(seen)).total_seconds() > (self.UPGRADE_REVISIT_MINUTES + 30) * 60:
                return "gone", {}
        cust = s.get("customer") if isinstance(s.get("customer"), str) else (s.get("customer") or {}).get("id")
        card = self._source_card(s)
        meta = {"offer_sku": offer["offer_sku"], "after_session": sh[:32]}
        if cust and card:
            # The same key for every click on this purchase: Stripe makes one payment however often it is pressed.
            st, pi = self.post("payment_intents", {
                "amount": offer["cents"], "currency": offer["currency"], "customer": cust, "payment_method": card["id"],
                "off_session": True, "confirm": True, "description": offer["name"], "metadata": meta},
                "upgrade-" + sh[:40])
            if st == 200 and pi.get("status") == "succeeded":
                self._upgrade_record(offer, s, session_id, email, "one click", pi.get("id"))
                return "paid", {"email": mask_email(email)}
            err = (pi.get("error") or {}) if isinstance(pi, dict) else {}
            if st == 0 or (st >= 500):
                return "error", {"message": "We could not reach the payment system. Nothing was charged. Please try again."}
            if st in (401, 403) or err.get("type") == "invalid_request_error" and err.get("code") not in (None, "authentication_required"):
                print("billing " + json.dumps({"at": now_iso(), "upgrade": "refused by Stripe", "status": st, "code": err.get("code")}), flush=True)
                return "error", {"message": "The upgrade could not be taken right now. Nothing was charged."}
            # authentication_required, card_declined, requires_action and the like: let the buyer pay on Stripe's page.
        if not base:
            return "error", {"message": "The upgrade could not be taken right now. Nothing was charged."}
        back = f"{base}/upgrade?session_id={session_id}"
        params = {"mode": "payment", "line_items": [{"quantity": 1, "price_data": {
            "currency": offer["currency"], "unit_amount": offer["cents"], "product_data": {"name": offer["name"]}}}],
            "success_url": back + "&paid={CHECKOUT_SESSION_ID}", "cancel_url": back, "metadata": meta,
            "payment_intent_data": {"description": offer["name"], "metadata": meta}}
        if cust:
            params["customer"] = cust
        else:
            params["customer_email"] = email
        st, cs = self.post("checkout/sessions", params, None)
        if st == 200 and str(cs.get("url", "")).startswith("https://"):
            return "checkout", {"url": cs["url"]}
        print("billing " + json.dumps({"at": now_iso(), "upgrade": "checkout not made", "status": st}), flush=True)
        return "error", {"message": "The upgrade could not be taken right now. Nothing was charged."}

    def _upgrade_return(self, offer, s, session_id, paid):
        """The buyer came back from Stripe's page: record the upgrade if that Checkout session really paid for it."""
        if not isinstance(paid, str) or not re.fullmatch(r"cs_(live|test)_[A-Za-z0-9]{10,200}", paid):
            return
        c = self.fetch(f"checkout/sessions/{paid}")
        meta = (c or {}).get("metadata") or {}
        if (c and c.get("payment_status") == "paid" and meta.get("offer_sku") == offer["offer_sku"]
                and meta.get("after_session") == session_hash(session_id)[:32]):
            self._upgrade_record(offer, s, session_id, self._source_email(s), "checkout", c.get("payment_intent"))

    def _upgrade_record(self, offer, s, session_id, email, via, payment):
        sh = session_hash(session_id)
        with self.lock:
            d = self.load()
            if sh in d["upgrades"]:
                return
            d["upgrades"][sh] = {"email": email, "at": now_iso(), "via": via, "payment": payment, "name": offer["name"],
                                 "cents": offer["cents"], "trial": "kept"}
            d["log"].append({"at": now_iso(), "email": email, "change": "upgrade paid", "via": via})
            self.save(d)
        print("billing " + json.dumps({"at": now_iso(), "email": email, "upgrade": "paid", "via": via}), flush=True)
        sub = s.get("subscription")
        sub = sub.get("id") if isinstance(sub, dict) else sub
        if offer["end_trial"] and sub:
            # The trial ends on its own date without charging them; they keep it until then.
            st, out = self.post(f"subscriptions/{sub}", {"cancel_at_period_end": True}, "upgrade-trial-" + sh[:40])
            with self.lock:
                d = self.load()
                if sh in d["upgrades"]:
                    d["upgrades"][sh]["trial"] = "ends without charge" if st == 200 else "still on: end it in Stripe"
                    self.save(d)
        url = os.environ.get("BUILDROOM_WELCOME_HOOK_URL", "").strip()
        if url:
            threading.Thread(target=self.send, args=(url, {"event": "upgrade_paid", "email": email, "offer": offer["name"]}),
                             daemon=True).start()

    # -- the host's view and switches (/admin)
    def view(self, grace_days, host_members, today=None):
        """Every builder payments have spoken about, what they would get, and the review list."""
        today = today or date.today()
        d = self.load()
        rows = []
        for email, rec in sorted(d["builders"].items()):
            pt = rec.get("paid_through")
            ok = rec.get("status") == "active" and (not pt or today <= date.fromisoformat(pt) + timedelta(days=grace_days))
            now_m = host_members.get(email) or {}
            rows.append({"email": email, "status": rec.get("status"), "paid_through": pt, "reason": rec.get("reason"),
                         "failed_at": rec.get("failed_at"), "last": rec.get("last"), "updated": rec.get("updated"),
                         "delivery": rec.get("delivery"), "file": (d["files"].get(email) or {}).get("issued"),
                         "manual": email in d["manual"], "payments_say": "allowed" if ok else "stopped",
                         "list_says": now_m.get("status", "not on list")})
        for email, f in sorted(d["files"].items()):  # someone given access by hand has a file too
            if email not in d["builders"]:
                rows.append({"email": email, "status": None, "paid_through": None, "manual": email in d["manual"],
                             "payments_say": "nothing yet", "list_says": (host_members.get(email) or {}).get("status", "not on list"),
                             "file": f.get("issued")})
        return {"mode": mode(), "one_file": one_file_on(), "builders": rows, "manual": d["manual"], "review": list(reversed(d["review"]))[:50],
                "log": list(reversed(d["log"]))[:50],
                "upgrades": sorted(({"email": u.get("email"), "at": u.get("at"), "via": u.get("via"), "name": u.get("name"),
                                     "trial": u.get("trial")} for u in d["upgrades"].values()), key=lambda u: u["at"] or "", reverse=True)[:100]}

    def admin(self, body):
        action, email = body.get("action"), norm(body.get("email"))
        with self.lock:
            d = self.load()
            if action == "manual" and email:
                if body.get("on") and email not in d["manual"]:
                    d["manual"].append(email)
                if not body.get("on"):
                    d["manual"] = [e for e in d["manual"] if e != email]
            elif action == "link" and email and str(body.get("customer", "")).startswith("cus_"):
                d["customers"][body["customer"]] = email
            elif action == "new_file" and email in d["files"]:
                d["files"].pop(email)
                d["log"].append({"at": now_iso(), "email": email, "change": "new file allowed"})
            elif action == "dismiss" and body.get("event"):
                d["review"] = [r for r in d["review"] if r.get("event") != body["event"]]
            else:
                return False
            self.save(d)
            return True


# ---------------------------------------------------------------------------- one-off sync against Stripe
def stripe_list(path, params):
    out, after = [], None
    while True:
        p = dict(params, limit=100, **({"starting_after": after} if after else {}))
        page = stripe_get(path, p)
        if not page:
            return out
        out += page.get("data", [])
        if not page.get("has_more") or not page.get("data"):
            return out
        after = page["data"][-1]["id"]


def sync_events(since_days=400):
    """Recent AI Momentum Studio payments rebuilt as the events the webhook would have seen, oldest first."""
    since = int(time.time()) - since_days * 86400
    evs = []
    for inv in stripe_list("invoices", {"status": "paid", "created[gte]": since}):
        evs.append({"id": "sync_" + inv["id"], "type": "invoice.paid", "created": inv.get("created"), "data": {"object": inv}})
    for sub in stripe_list("subscriptions", {"status": "canceled"}):
        evs.append({"id": "sync_" + sub["id"], "type": "customer.subscription.deleted", "created": sub.get("ended_at") or sub.get("created"), "data": {"object": sub}})
    for ch in stripe_list("charges", {"created[gte]": since}):
        if ch.get("status") == "succeeded" and charge_pattern().search(ch.get("description") or ""):
            evs.append({"id": "sync_" + ch["id"], "type": "charge.succeeded", "created": ch.get("created"), "data": {"object": ch}})
            if ch.get("refunded"):
                evs.append({"id": "sync_r_" + ch["id"], "type": "charge.refunded", "created": ch.get("created"), "data": {"object": ch}})
    return sorted(evs, key=lambda e: int(e.get("created") or 0))


def host_member_emails(members_path, data_dir):
    emails = set()
    env = os.environ.get("BUILDROOM_MEMBERS_JSON")
    try:
        data = json.loads(env) if env else json.loads(Path(members_path).read_text(encoding="utf-8"))
        emails |= {norm(m.get("email")) for m in data.get("builders", [])}
    except (OSError, ValueError):
        pass
    try:
        emails |= {norm(m.get("email")) for m in json.loads((Path(data_dir) / "signups.json").read_text(encoding="utf-8")).get("builders", [])}
    except (OSError, ValueError, TypeError):
        pass
    return emails


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sync", help="rebuild billing.json from Stripe; prints the result, writes only with --apply")
    s.add_argument("--builders", default=str(Path(__file__).resolve().parent / "builders.json"))
    s.add_argument("--data-dir", default=os.environ.get("BUILDROOM_DATA_DIR", ""))
    s.add_argument("--days", type=int, default=400)
    s.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    if not os.environ.get("STRIPE_API_KEY") or not products():
        print("Set STRIPE_API_KEY (read-only key) and BUILDROOM_STRIPE_PRODUCTS first.")
        return 1
    emails = host_member_emails(a.builders, a.data_dir)
    target = Billing(a.data_dir if a.apply else None, lambda: emails)
    os.environ["BUILDROOM_BILLING_MODE"] = "observe"  # recording is the same in every mode; this only keeps "off" from skipping it
    if not a.apply and a.data_dir:  # start from what is already recorded, so the dry run shows the real result
        target._mem = Billing(a.data_dir, lambda: emails).load()
    for ev in sync_events(a.days):
        target.handle(ev)
    v = target.view(7, {e: {"status": "listed"} for e in emails})
    print(f"\n{'email':<40} {'payments say':<13} {'paid through':<12} reason")
    for r in v["builders"]:
        print(f"{r['email']:<40} {r['payments_say']:<13} {r['paid_through'] or '-':<12} {r['reason'] or ''}")
    unpaid = sorted(emails - {r["email"] for r in v["builders"]})
    print(f"\nOn the builder list with no AI Momentum Studio payment found in Stripe ({len(unpaid)}): mark them Manual on /admin if they are comped.")
    for e in unpaid:
        print("  " + e)
    print(f"\nNeeds a look: {len(v['review'])} payments (not on the builder list, partial refunds, disputes).")
    print("Written to billing.json." if a.apply else "Dry run: nothing written. Add --apply to save.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
