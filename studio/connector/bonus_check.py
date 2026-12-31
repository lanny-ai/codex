"""One question from the bonus page: did this email earn the event bonuses? Standard library only.
The same file sits beside billing.py in both stores. It reads billing.json and changes no one's access to anything.

    BONUS_ANSWER_URL    the bonus page's own https address for answers. Off without it.
    BONUS_PAGE_URL      where a buyer opens them; Studio shows it on the page after paying.
    BONUS_UNTIL         the last moment an order may be paid. Each store has its own.
    BONUS_SKUS          the offers that count: their labels with commas between, or "all" for every offer this store itself takes, and
    BONUS_PRICES        their prices in cents, for a store that writes the paid time down here (see note()).

No key is shared. Anyone may ask, and everyone hears the same "taken". The real answer goes only to BONUS_ANSWER_URL, with the asker's own
number, and no email. So a stranger who asks learns nothing, and the bonus page throws away an answer to a number it never sent."""
import json, os, re, threading, time, urllib.request
from datetime import datetime, timezone

from billing import checkout_skus, norm

ID = re.compile(r"[A-Za-z0-9_-]{43}")
EMAIL = re.compile(r"[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,24}")
PER_EMAIL, PER_IP, PER_HOUR = 24, 2000, 6000   # questions in an hour. The bonus page itself is one address


def stamp(text):
    try:
        return datetime.fromisoformat(text).timestamp()
    except (TypeError, ValueError):
        return None


def setting(name):
    return os.environ.get(name, "").strip()


def offers():
    """The labels that count. "all" follows the store's own list, so a new or renamed label can't turn a paid buyer away; the price still has to match."""
    text = setting("BONUS_SKUS")
    return set(checkout_skus()) if text.lower() == "all" else {x.strip() for x in text.split(",") if x.strip()}


def answer_url():
    url = setting("BONUS_ANSWER_URL")
    return url if re.fullmatch(r"https://[A-Za-z0-9.-]+(:\d+)?/[A-Za-z0-9/_-]*", url) else ""


def post(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST", headers={"Content-Type": "application/json", "User-Agent": "bonus-check/1"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return 200 <= r.status < 300


class Check:
    """box: "builders" or "builders", the name of the list in billing.json. earned(rec): that store's own rule for a paid, on-time order.
    live(email, rec): whether the order stands today."""

    def __init__(self, billing, box, earned=None, live=None, send=post, clock=time.time):
        self.billing, self.box, self.send, self.clock, self.hits = billing, box, send, clock, {}
        self.earned = earned or self.paid_in_time
        self.live = live or (lambda email, rec: rec.get("status") == "active")

    def paid_in_time(self, rec):
        paid, until = stamp(rec.get("bought")), stamp(setting("BONUS_UNTIL"))
        return bool(paid and until and paid <= until)

    def state(self, email):
        d = self.billing.load()
        rec = d[self.box].get(norm(email))
        if not rec:
            return "no"
        if norm(email) in d["manual"]:
            return "look"                      # access here is set by hand, so a person decides
        if not self.live(norm(email), rec):
            return "refunded" if rec.get("money_back") or rec.get("reason") in ("refunded", "disputed") else "ended"
        return "yes" if self.earned(rec) else "no"

    # -- the question
    def _room(self, key, limit):
        now = self.clock()
        if len(self.hits) > 5000:
            self.hits.clear()
        recent = [t for t in self.hits.get(key, []) if now - t < 3600]
        self.hits[key] = recent + ([now] if len(recent) < limit else [])
        return len(recent) < limit

    def take(self, body, ip="", wait=False):
        """Always the same reply. The answer, if there is one, goes out on its own."""
        if answer_url() and isinstance(body, dict) and isinstance(body.get("email"), str) and isinstance(body.get("id"), str):
            if len(body["email"]) <= 200 and EMAIL.fullmatch(body["email"].strip()) and ID.fullmatch(body["id"]) and self._room("ip " + ip, PER_IP) and self._room("@" + norm(body["email"]), PER_EMAIL) and self._room("", PER_HOUR):
                t = threading.Thread(target=self._reply, args=(body["email"], body["id"]), daemon=True)
                t.start()
                if wait:
                    t.join()
        return {"ok": True}

    def _reply(self, email, number):
        try:
            self.send(answer_url(), {"id": number, "state": self.state(email)})
        except Exception:
            pass                               # the page asks again by itself

    # -- what the record needs that billing.py does not write down
    def note(self, event):
        """Called with every verified Stripe event after billing.py has dealt with it. Adds the time a full-price order was paid ("bought"),
        and marks a full refund. Touches nothing that decides access, and a mistake here can never hold up a payment."""
        try:
            return self._note(event)
        except Exception as e:
            print("bonus " + json.dumps({"note": type(e).__name__}), flush=True)
            return False

    def _note(self, event):
        typ, obj = str(event.get("type", "")), (event.get("data") or {}).get("object") or {}
        prices = {int(x) for x in re.findall(r"\d+", setting("BONUS_PRICES"))}
        when = datetime.fromtimestamp(int(event.get("created") or self.clock()), timezone.utc).isoformat(timespec="seconds")
        with self.billing.lock:
            d, changed = self.billing.load(), False
            box = d[self.box]
            if typ in ("checkout.session.completed", "checkout.session.async_payment_succeeded") and obj.get("payment_status") == "paid":
                skus = offers()
                rec = box.get(norm((obj.get("customer_details") or {}).get("email") or obj.get("customer_email")))
                if rec and rec.get("status") == "active" and (stamp(when) or 0) > (stamp(rec.get("money_back")) or 0) and rec.pop("money_back", None):
                    changed = True             # they came back after a refund
                if rec and rec.get("status") == "active" and (obj.get("metadata") or {}).get("offer_sku") in skus and obj.get("amount_subtotal") in prices:
                    if not rec.get("bought"):
                        rec["bought"] = when
                        changed = True
            elif typ == "charge.refunded" and obj.get("refunded") and obj.get("amount") in prices:
                cust = obj.get("customer") if isinstance(obj.get("customer"), str) else (obj.get("customer") or {}).get("id")
                rec = box.get(d["customers"].get(cust) or norm((obj.get("billing_details") or {}).get("email") or obj.get("receipt_email")))
                if rec:
                    rec["money_back"] = when
                    changed = True
            for rec in box.values() if setting("BONUS_SKUS") else ():   # an order that ended is not an order any more: buying again starts over
                if rec.get("status") == "lapsed" and rec.get("bought"):
                    rec.pop("bought")
                    changed = True
            if changed:
                self.billing.save(d)
        return changed
