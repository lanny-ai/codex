"""The offers a buyer sees once, after paying and before their welcome page. Standard library only.

A buyer pays for 5 Minutes to Freedom on Stripe's page and lands on /welcome. When an offer is on, that address sends them to
/upgrade first, which shows one offer after the other (upgrade.json, in order) and then lets them through. One rule stands above
the rest: whatever happens here (a yes, a no, a declined card, a closed tab, Stripe not answering), the way to the welcome page
stays open and nothing about the first order changes.

What an offer needs before anyone sees it. If one thing is missing it is skipped, and no page mentions it:
    its switch          the host setting named in upgrade.json, set to "on"
    its price(s)        in upgrade.json, in cents
    its Stripe price    the host setting named in upgrade.json holds a price id (price_...). It is made by hand when the offer goes
                        live. Before the page shows, this server reads that price from Stripe: same amount, US dollars, once a year,
                        and on a product that opens nothing else (see "Kept apart" below).
    its words           the words file named in upgrade.json, with every part filled in
    STRIPE_API_KEY      with write access to Subscriptions and Checkout Sessions, read access to Prices and Payment Methods
    its video           is optional. With one cut for each kind of buyer, only the cut that is true for this buyer ever plays.

A yes starts a yearly subscription on the card the buyer just used. Stripe is asked to start it only if the first payment goes
through. When the bank wants the buyer to confirm, the card is declined, or there is no card on file, the buyer goes to Stripe's
own page for the same price. However often the button is pressed, there is one charge. Every attempt is written down before Stripe hears
of it ("upgrade_open" in billing.json) and carries its own key. A press while an attempt has no known end repeats that attempt with
the same key, or opens the same Stripe page, and never starts a second one. An attempt whose answer got lost is looked up in Stripe
afterwards, so a payment can't stay unwritten.

The computers. An offer can come with something there are only a few of ("computers" in upgrade.json). One is set aside, under the lock,
before a card is charged, and it is part of that attempt. So two people can't both be promised the last one.
    left        = how many there were (the host setting UPGRADE_COMPUTERS, or the number in upgrade.json) less the orders that were
                  promised one, less the ones set aside for someone paying right now.
    set aside   ends when the payment is written down, when the card fails and no page was opened, or when Stripe says its page has
                  expired or was called off. Stripe's page is payable for 31 minutes and the computer stays set aside until Stripe itself
                  says it can't be paid any more. If Stripe can't be asked, it stays set aside.
    the page    says what is true when it opens, asks again while it is open, and sends what it showed along with the press. If it
                  showed a computer and none is left, nothing is charged and the page shows the new terms.
    a refund    gives nothing back. The owner does, with the button on the payments page or a higher UPGRADE_COMPUTERS.

Kept apart. The offers are subscriptions of their own. They must be on a product that is not in BUILDROOM_STRIPE_PRODUCTS, under a
label that is not in BUILDROOM_CHECKOUT_SKUS. Then billing.py does not hear about them: a payment, a failed renewal, a refund or a
cancel of an offer leaves the first order's access alone, and the other way round. An offer that breaks this is not shown.

    UPGRADE_HOOK_URL    optional https address, private like a password. Told {"event": "upgrade_paid" | "upgrade_ended" |
                        "upgrade_payment_failed", "email", "offer", "offer_sku", "plan", "price", "computer"}. A message that did not get through
                        goes again with the next payment event and at the next start.
    UPGRADE_COMPUTERS   optional, how many computers there were to begin with. A number. Anything else counts as none.
    UPGRADE_MEDIA       optional, for putting the videos on the data volume: {"upgrade.mp4": ["https://...", "sha256"], ...}
    UPGRADE_LOOK        optional, a long random word: /upgrade/look/<word> is the owner's own copy of the pages to click through.
                        Nothing is charged there.

billing.json keeps, for a purchase's fingerprint: which offers were seen and when, the answer, and for a yes the email, the time and
Stripe's subscription number, and whether a computer was promised. While an attempt is open, Stripe's customer and page numbers too. Never a card number, a key or the address of a Checkout page."""
import hashlib, hmac, html, json, os, re, secrets, threading, time, urllib.request
from datetime import datetime, timezone
from pathlib import Path

import billing as pay

HERE = Path(__file__).resolve().parent
SOURCE = re.compile(r"cs_(live|test)_[A-Za-z0-9]{10,200}")
PRICE = re.compile(r"price_[A-Za-z0-9]{8,80}")
REVISIT = 30 * 60        # a reload, a slow connection or a look at another tab within this time still shows the offer
PAGE_OPEN = 31 * 60      # how long Stripe's own page can be paid. Stripe takes no less than 30 minutes
LOOK_UP = 10 * 60        # an attempt with no answer this old is looked up in Stripe
CUTS = ("platinum-computer-after-yes", "platinum-after-yes", "platinum-computer-after-no", "platinum-after-no")
MEDIA = {n + end: kind for n in ("upgrade", "platinum", *CUTS) for end, kind in ((".mp4", "video/mp4"), (".jpg", "image/jpeg"), ("-loop.mp4", "video/mp4"))}
MAX_MEDIA = 160_000_000
UNSURE = ("We couldn't reach the payment system, so we don't know yet if that went through. Please press the button once more. "
          "You can't be charged twice for this.")
NOT_NOW = "That didn't go through, and nothing was charged. You can try again, or keep going with the link below."


def setting(name):
    return os.environ.get(name, "").strip()


def dollars(cents):
    return "${:,}".format(cents // 100) if cents % 100 == 0 else "${:,.2f}".format(cents / 100)


def esc(text):
    return re.sub(r"(\d) (AM|PM)\b", r"\1&nbsp;\2", html.escape(str(text), quote=True))  # a time never breaks over two lines


# -- the offers, as set up
def config(path=None):
    try:
        c = json.loads(Path(path or HERE / "upgrade.json").read_text(encoding="utf-8"))
        return c if isinstance(c, dict) and isinstance(c.get("offers"), list) else None
    except (OSError, ValueError):
        return None


WORDS_NEEDED = ("strip", "headline", "lead", "button", "under the button", "no", "what you get", "order heading", "order list", "price note", "renewal",
                "order button", "small print", "access", "questions", "after a yes")


def words(path):
    """An offer's page words: {part: text}, and what is missing. "## name" opens a part; lines starting with // are notes."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return {}, ["the words file is not there"]
    parts, now = {}, None
    for line in text.splitlines():
        m = re.match(r"##\s+(.+?)\s*$", line)
        if m:
            now = m[1].lower()
            parts[now] = []
        elif now and not line.lstrip().startswith("//"):
            parts[now].append(line.rstrip())
    parts = {k: "\n".join(v).strip() for k, v in parts.items()}
    missing = [k for k in WORDS_NEEDED if not parts.get(k)] + [k for k, v in parts.items() if "TODO" in v]
    return parts, missing


class Upsells:
    def __init__(self, billing, clock=time.time, here=HERE):
        self.billing, self.clock, self.here = billing, clock, Path(here)
        self.prices, self.sources, self.busy, self.asked, self.gate = {}, {}, {}, {}, threading.Lock()

    # -- what is on
    def _price_ok(self, pid, cents):
        """None when Stripe's price is what the page says, or why not. A good answer is kept for an hour, a bad one for half a minute."""
        now, had = self.clock(), self.prices.get((pid, cents))
        if had and now - had[0] < (3600 if had[1] is None else 30):
            return had[1]
        p = self.billing.fetch(f"prices/{pid}")
        if not isinstance(p, dict):
            if had and had[1] is None and now - had[0] < 86400:
                return None                   # it was right today, and Stripe is not answering: do not take the page down for that
            why = "Stripe could not be asked about the price"
        else:
            r, product = p.get("recurring") or {}, p.get("product")
            product = product.get("id") if isinstance(product, dict) else product
            why = ("the price is not active" if not p.get("active") else
                   "the price in Stripe is not the one on the page" if p.get("unit_amount") != cents or p.get("currency") != "usd" else
                   "the price does not renew once a year" if r.get("interval") != "year" or r.get("interval_count") != 1 else
                   "the price starts with free days, so a yes would charge nothing" if r.get("trial_period_days") else
                   "the price is on a product that opens the first order's access: make a product of its own" if product in pay.products() else None)
        self.prices[(pid, cents)] = (now, why)
        return why

    def check(self):
        """Every offer in upgrade.json with what is missing: [(offer, [why not])]. An empty list of reasons means it is on."""
        c, out = config(self.here / "upgrade.json"), []
        for o in (c or {}).get("offers", []):
            why = [] if setting(o.get("switch", "")).lower() == "on" else ["it is switched off"]
            plans = {}
            for name, p in (o.get("plans") or {}).items():
                cents, pid = p.get("cents"), setting(p.get("price_setting", ""))
                if not isinstance(cents, int) or cents <= 0:
                    why.append(f"no price is set ({name})")
                elif not PRICE.fullmatch(pid):
                    why.append(f"no Stripe price id is set ({p.get('price_setting')})")
                else:
                    plans[name] = {"cents": cents, "price": pid}
            missing = words(self.here / str(o.get("words")))[1]
            missing = missing or self.gaps(o)
            why += ["words still missing: " + ", ".join(missing)] if missing else []
            if o.get("offer_sku") in pay.checkout_skus():
                why.append("its label also opens the first order's access")
            if not setting("STRIPE_API_KEY"):
                why.append("no Stripe key is set")
            if not why:
                why = [w for w in (self._price_ok(p["price"], p["cents"]) for p in plans.values()) if w]
            out.append(({**o, "plans": plans, "after": c.get("after") or [], "hours": c.get("hours", 72)}, why))
        return out

    def gaps(self, o):
        """Parts that would be empty for one kind of buyer, because every line in them is meant for another kind."""
        w = words(self.here / str(o.get("words")))[0]
        return sorted({f"{k} ({plan}{', computer' if c else ', no computer' if o.get('computers') else ''})" for k in WORDS_NEEDED if w.get(k) for plan in o.get("plans") or {}
                       for c in ((True, False) if o.get("computers") else (False,)) for more in (True, False) if not fit(w[k], {"plan": plan, "computer": c, "more": more}, "$1")})

    def offers(self):
        try:
            return [o for o, why in self.check() if not why]
        except Exception as e:                # a mistake in the set-up must never stand between a buyer and the welcome page
            print("upgrade " + json.dumps({"offers": type(e).__name__}), flush=True)
            return []

    # -- the purchase a buyer comes from
    def source(self, sid, offers):
        """Stripe's Checkout record of the first order, when it may be shown an offer, or None."""
        if not offers or not isinstance(sid, str) or not SOURCE.fullmatch(sid):
            return None
        sh, now = pay.session_hash(sid), self.clock()
        had = self.sources.get(sh)
        if had and now - had[0] < 900:
            s = had[1]
        else:
            s = self.billing.fetch(f"checkout/sessions/{sid}", {"expand[]": ["subscription.default_payment_method"]})
            if not s or s.get("payment_status") != "paid" or s.get("status") != "complete":
                return None
            if len(self.sources) > 2000:
                self.sources.clear()
            self.sources[sh] = (now, s)
        first = offers[0]
        # Told apart by the dashboard label on the payment link, because older, cheaper links carry the same offer_sku.
        if (s.get("metadata") or {}).get("dashboard") not in first["after"] or now - int(s.get("created") or 0) > first["hours"] * 3600:
            return None
        return s

    @staticmethod
    def email(s):
        return pay.norm((s.get("customer_details") or {}).get("email") or s.get("customer_email"))

    @staticmethod
    def card(s):
        sub = s.get("subscription") if isinstance(s.get("subscription"), dict) else {}
        pm = sub.get("default_payment_method")
        return pm if isinstance(pm, dict) and pm.get("id") else None

    @staticmethod
    def has(d, sh, email, oid):
        """True when this order, or this person, already has the offer and it has not ended."""
        return any(u.get("offer") == oid and not u.get("ended") and (k.startswith(sh) or (email and u.get("email") == email))
                   for k, u in d["upgrades"].items())

    def plan(self, d, sh, email, o):
        """(name, plan) this buyer is offered: with or without the first offer in hand."""
        name = "one" if "one" in o["plans"] else "with" if self.has(d, sh, email, o.get("needs")) else "without"
        return name, o["plans"][name]

    # -- the computers
    def computers(self, d, o):
        """How many there were, how many orders were promised one, how many are set aside for someone paying now, how many are left."""
        c, raw = o.get("computers") or {}, setting((o.get("computers") or {}).get("setting", "-"))
        start = int(raw) if re.fullmatch(r"[0-9]{1,3}", raw) else 0 if raw else int(c.get("count") or 0)
        if not self.billing.path:
            start = 0                         # nothing would remember the count after a restart, so nothing is promised
        promised = sum(1 for u in d["upgrades"].values() if u.get("offer") == o["id"] and u.get("computer") is True)
        held = sum(1 for k, a in d.get("upgrade_open", {}).items() if k.endswith(":" + o["id"]) and a.get("computer"))
        return {"start": start, "promised": promised, "held": held, "left": max(0, start - promised - held)}

    def terms(self, sid, oid, computer):
        """An open page asks if what it shows is still true. It only ever hears that a computer it shows is gone."""
        o = next((x for x in (config(self.here / "upgrade.json") or {}).get("offers", []) if x.get("id") == oid and x.get("computers")), None)
        if not o or computer is not True or not isinstance(sid, str) or not SOURCE.fullmatch(sid):
            return {"state": "same"}
        sh = pay.session_hash(sid)
        with self.billing.lock:
            d = self.billing.load()
            if (d.get("upgrade_open", {}).get(f"{sh}:{oid}") or {}).get("computer") or self.computers(d, o)["left"] or self.has(d, sh, None, oid):
                return {"state": "same"}
            self._again(d, sh, oid)
        return {"state": "changed", "computer": False}

    def _again(self, d, sh, oid):
        """The page changes under the buyer, so the time it can be shown starts over. Never for someone who said no."""
        m = (d.get("upgrade_seen", {}).get(sh) or {}).get(oid)
        if m and not m.get("no"):
            m["at"] = self.clock()
            self.billing.save(d)

    def step(self, sid, paid=None, back=False):
        """What this buyer sees now: ("offer", info), ("done", info) or ("welcome", {}). A visit counts as the one time it is shown."""
        offers = self.offers()
        s = self.source(sid, offers)
        if not s:
            return "welcome", {}
        sh, email, now = pay.session_hash(sid), self.email(s), self.clock()
        if paid:
            self.returned(offers, sh, paid)
        if back:                              # back from Stripe's page without paying: that page is called off, and a computer is free again
            for o in offers:
                self.cancel(sh, o["id"])
        with self.billing.lock:
            d = self.billing.load()
            seen = d.setdefault("upgrade_seen", {})
            mine = seen.setdefault(sh, {})
            for i, o in enumerate(offers):
                if self.has(d, sh, email, o["id"]):
                    continue
                m = mine.setdefault(o["id"], {})
                if m.get("no") or (m.get("at") and now - m["at"] > REVISIT):
                    continue
                m.setdefault("at", now)
                self._keep(d, seen)
                name, p = self.plan(d, sh, email, o)
                mine_open = d.get("upgrade_open", {}).get(f"{sh}:{o['id']}") or {}
                computer = bool(o.get("computers") and (mine_open.get("computer") or self.computers(d, o)["left"]))
                return "offer", {"offer": o, "plan": name, "cents": p["cents"], "computer": computer, "asked": not o.get("needs") or any(x["id"] == o["needs"] for x in offers), "card": pay.card_words(self.card(s)) or "",
                                 "saved": bool(self.card(s) and s.get("customer")), "more": any(
                                     not self.has(d, sh, email, x["id"]) and not (mine.get(x["id"]) or {}).get("no") for x in offers[i + 1:])}
            got = {u["offer"]: {"plan": u.get("plan"), "computer": u.get("computer") is True} for k, u in d["upgrades"].items() if k.startswith(sh) and not u.get("ended")}
            if got and now - mine.setdefault("done", now) <= REVISIT:
                self._keep(d, seen)
                return "done", {"got": got, "email": pay.mask_email(email)}
        return "welcome", {}

    def _keep(self, d, seen):
        d["upgrade_seen"] = dict(list(seen.items())[-pay.KEEP_SEEN:])
        self.billing.save(d)

    def decline(self, sid, oid):
        if not isinstance(sid, str) or not SOURCE.fullmatch(sid) or oid not in {o.get("id") for o in (config(self.here / "upgrade.json") or {}).get("offers", [])}:
            return
        with self.billing.lock:
            d = self.billing.load()
            seen = d.setdefault("upgrade_seen", {})
            seen.setdefault(pay.session_hash(sid), {}).setdefault(oid, {"at": self.clock()})["no"] = True
            self._keep(d, seen)
        self.cancel(pay.session_hash(sid), oid)

    # -- one attempt to pay, from before the card is asked until its end is known
    def _attempt(self, key):
        with self.billing.lock:
            return (self.billing.load().get("upgrade_open") or {}).get(key)

    def _drop(self, key):
        """The attempt ended with no payment. Whatever was set aside for it is free again."""
        with self.billing.lock:
            d = self.billing.load()
            if d.get("upgrade_open", {}).pop(key, None):
                self.billing.save(d)

    def _bought(self, cust, sh, sku):
        """The running subscription this purchase already has for an offer, {} when there is none, None when Stripe can't be asked."""
        r = self.billing.fetch("subscriptions", {"customer": cust, "status": "all", "limit": 100})
        if not isinstance(r, dict) or not isinstance(r.get("data"), list):
            return None
        return next((s for s in r["data"] if s.get("status") in ("active", "trialing", "past_due") and (s.get("metadata") or {}).get("after_purchase") == sh
                     and s["metadata"].get("offer_sku") == sku), {})

    def _settle(self, key, force=False):
        """Ask Stripe how an attempt ended. none: no attempt, or it ended with no payment. paid: written down now. open: Stripe's page can
        still be paid, at the address that comes along. again: no answer yet, the same attempt may be repeated. unsure: Stripe can't say.
        force: the attempt must end now, so an open page is called off."""
        a, now = self._attempt(key), self.clock()
        if not a:
            return "none", None
        if a.get("page"):
            c = self.billing.fetch(f"checkout/sessions/{a['page']}")
            if not isinstance(c, dict):
                return "unsure", None
            if c.get("payment_status") == "paid":
                self._from(c.get("metadata"), self.email(c) or a.get("email"), "Stripe's page", c.get("subscription"), c.get("amount_total"))
                return "paid", None
            if c.get("status") == "open" and not force and now < a["until"]:
                return "open", c.get("url")
            if c.get("status") == "open" and self.billing.post(f"checkout/sessions/{a['page']}/expire", {}, None)[0] != 200:
                return "unsure", None
            if c.get("status") not in ("open", "expired"):
                return "unsure", None
            self._drop(key)
            return "none", None
        if now < a["at"] + (60 if force else LOOK_UP):
            return ("unsure" if force else "again"), None
        s = self._bought(a.get("customer"), key.partition(":")[0], a.get("sku")) if a.get("customer") else {}
        if s is None:
            return "unsure", None
        if s:
            self._from(s.get("metadata"), a.get("email"), "one click", s)
            return "paid", None
        self._drop(key)
        return "none", None

    def cancel(self, sh, oid):
        """The buyer turned away from Stripe's page. An attempt on the saved card is left alone: it ends by itself."""
        key = f"{sh}:{oid}"
        a = self._attempt(key)
        if a and a.get("page"):
            with self._turn((a.get("email") or sh) + oid):
                self._settle(key, force=True)

    def sweep(self):
        """Attempts whose time is up. Asked about one at a time, each at most once a minute."""
        now, due = self.clock(), []
        with self.billing.lock:
            for key, a in (self.billing.load().get("upgrade_open") or {}).items():
                if now >= (a["until"] + 5 if a.get("page") else a["at"] + LOOK_UP) and now >= self.asked.get(key, 0) + 60:
                    self.asked[key] = now
                    due.append((key, a))
        for key, a in due:
            turn = self._turn((a.get("email") or key.partition(":")[0]) + key.partition(":")[2])
            if turn.acquire(blocking=False):  # someone is pressing right now: they settle it themselves
                try:
                    self._settle(key)
                finally:
                    turn.release()
        if len(self.asked) > 5000:
            self.asked.clear()

    # -- a yes
    def _turn(self, name):
        """One press at a time for one person and one offer."""
        with self.gate:
            if len(self.busy) > 50000:
                self.busy = {k: v for k, v in self.busy.items() if v.locked()}
            return self.busy.setdefault(name, threading.Lock())

    def buy(self, sid, oid, cents, base, computer=None):
        """Returns (state, info). on: nothing to sell here, go on. changed: the page is out of date, load it again. paid: done now.
        checkout: go to info["url"], Stripe's page. error: info["message"] says what happened."""
        try:
            return self._buy(sid, oid, cents, base, computer)
        except Exception as e:                # the attempt is on disk from before the charge, so its end is found later
            print("upgrade " + json.dumps({"at": pay.now_iso(), "offer": str(oid)[:20], "buy": type(e).__name__}), flush=True)
            return "error", {"message": UNSURE}

    def _buy(self, sid, oid, cents, base, computer):
        offers = self.offers()
        o = next((x for x in offers if x["id"] == oid), None)
        s = self.source(sid, offers) if o else None
        if not s:
            return "on", {}
        sh, email, limited = pay.session_hash(sid), self.email(s), bool(o.get("computers"))
        key, cust, card = f"{sh}:{oid}", s.get("customer") if isinstance(s.get("customer"), str) else (s.get("customer") or {}).get("id"), self.card(s)
        with self._turn((email or sh) + oid):
            state, url = self._settle(key)
            with self.billing.lock:           # the same person, coming from a second first order, with a payment page still open there
                twins = [k for k, x in (self.billing.load().get("upgrade_open") or {}).items() if email and x.get("email") == email and k != key and k.endswith(":" + oid)]
            for k in twins:
                end = self._settle(k, force=True)[0]
                state = end if end in ("paid", "unsure") else state
            for _ in range(2):
                if state in ("paid", "unsure"):
                    return ("paid", {}) if state == "paid" else ("error", {"message": UNSURE})
                with self.billing.lock:
                    d = self.billing.load()
                    if self.has(d, sh, email, oid):
                        return "paid", {}
                    if ((d.get("upgrade_seen", {}).get(sh) or {}).get(oid) or {}).get("no"):
                        return "on", {}
                    name, p = self.plan(d, sh, email, o)
                    a = d.setdefault("upgrade_open", {}).get(key)
                    if not a or a["price"] == p["price"]:
                        have = self.computers(d, o) if limited else {}
                        got = bool(a["computer"] if a else have.get("left"))
                        # The page sends what it showed. Less than that is never charged for; a computer that came free meanwhile is included.
                        if cents != p["cents"] or (limited and computer is not False and not got):
                            self._again(d, sh, oid)
                            return "changed", {"computer": got} if limited else {}
                        fresh = not a
                        if fresh:
                            a = {"try": secrets.token_hex(12), "at": self.clock(), "price": p["price"], "sku": o["offer_sku"], "plan": name, "email": email, "customer": cust, "computer": got,
                                 **({"missed": True} if limited and not got and have["promised"] < have["start"] else {})}
                            d["upgrade_open"][key] = a
                            self.billing.save(d)
                        break
                state, url = self._settle(key, force=True)   # begun at the other price: that attempt has to end before this one starts
            else:
                return "error", {"message": UNSURE}
            if state == "open" and url:
                return "checkout", {"url": url}
            partner = str(s.get("client_reference_id") or "")
            partner = partner if re.fullmatch(r"partner-[a-z]{2,8}", partner) else None
            meta = {"offer_sku": o["offer_sku"], "dashboard": o["dashboard"], "plan": name, "after_purchase": sh, **({"partner": partner} if partner else {}),
                    **({"computer": "yes" if got else "no"} if limited else {})}
            tag, called = f"upgrade-{oid}-{a['try']}", o["name"] + (", " + o["computers"]["on_the_order"] if got else "")
            if cust and card:
                old = self._bought(cust, sh, o["offer_sku"]) if fresh else None
                if old:                       # paid before, and the record of it is gone: written down again, not charged again
                    self._from(old.get("metadata"), email, "one click", old)
                    return "paid", {}
                ask = {"customer": cust, "items": [{"price": p["price"]}], "default_payment_method": card["id"], "off_session": True,
                       "payment_behavior": "error_if_incomplete", "description": called, "metadata": meta}
                st, sub = 0, {}
                for wait in (0, 1, 2):        # no answer, or the same press still being dealt with: ask again with the same key
                    time.sleep(wait if self.clock is time.time else 0)
                    st, sub = self.billing.post("subscriptions", ask, tag)
                    if st and st < 500 and st not in (409, 429):
                        break
                sub = sub if isinstance(sub, dict) else {}
                if st == 200 and sub.get("status") in ("active", "trialing"):
                    self.record(sh, oid, email, "one click", sub.get("id"), p["cents"], name, o["name"], got if limited else None)
                    return "paid", {}
                if st != 402:
                    err = sub.get("error") or {}
                    print("upgrade " + json.dumps({"at": pay.now_iso(), "offer": oid, "stripe": st, "status": sub.get("status"), "code": err.get("code"), "type": err.get("type")}), flush=True)
                    if st == 0 or st >= 500 or st in (200, 409, 429) or err.get("type") == "idempotency_error":
                        return "error", {"message": UNSURE}
                    if st in (401, 403):
                        self._drop(key)
                        return "error", {"message": NOT_NOW}
                # 402: declined, or the bank wants the buyer to confirm. Nothing was started. 400 and 404: the saved card or customer
                # can't be used this way. Either way the buyer can pay on Stripe's own page.
            # That page takes cards only, so it is paid or not paid at once, and it says what comes with the order.
            back, until = f"{base}/upgrade?session_id={sid}", int(self.clock()) + PAGE_OPEN
            says = " ".join(fit(words(self.here / o["words"])[0].get("stripe page", ""), {"plan": name, "computer": got}, dollars(p["cents"])).split())
            page = {"mode": "subscription", "line_items": [{"price": p["price"], "quantity": 1}], "success_url": back + "&paid={CHECKOUT_SESSION_ID}",
                    "cancel_url": back + "&back=1", "metadata": meta, "subscription_data": {"description": called, "metadata": meta}, "payment_method_types": ["card"],
                    "expires_at": until, **({"custom_text": {"submit": {"message": says[:1100]}}} if says else {}), **({"client_reference_id": partner} if partner else {}),
                    **({"customer": cust} if cust else {"customer_email": email})}
            st, cs = 0, {}
            for _ in range(2 if base else 0):
                st, cs = self.billing.post("checkout/sessions", page, tag + "-page")
                if st and st < 500:
                    break
            if st == 200 and str(cs.get("url", "")).startswith("https://") and SOURCE.fullmatch(str(cs.get("id"))):
                with self.billing.lock:       # on disk before the buyer gets the address. A page whose address nobody has can't be paid.
                    d = self.billing.load()
                    d["upgrade_open"][key].update(page=cs["id"], until=until)
                    self.billing.save(d)
                return "checkout", {"url": cs["url"]}
            print("upgrade " + json.dumps({"at": pay.now_iso(), "offer": oid, "page": "not made", "stripe": st}), flush=True)
            self._drop(key)
            return "error", {"message": NOT_NOW}

    def returned(self, offers, sh, paid):
        """Back from Stripe's page: written down if that page was really paid, for this purchase and one of these offers."""
        if not isinstance(paid, str) or not SOURCE.fullmatch(paid):
            return
        c = self.billing.fetch(f"checkout/sessions/{paid}") or {}
        if c.get("payment_status") == "paid" and (c.get("metadata") or {}).get("after_purchase") == sh:
            self._from(c.get("metadata"), self.email(c), "Stripe's page", c.get("subscription"), c.get("amount_total"))

    def _from(self, meta, email, via, sub, paid=None):
        """Write a purchase down from the labels Stripe sends back. Returns True when it was one of these offers."""
        meta = meta if isinstance(meta, dict) else {}
        o = next((x for x in (config(self.here / "upgrade.json") or {}).get("offers", []) if x.get("offer_sku") == meta.get("offer_sku")), None)
        sh = str(meta.get("after_purchase") or "")
        if not o or not re.fullmatch(r"[0-9a-f]{64}", sh):
            return False
        sub = sub.get("id") if isinstance(sub, dict) else sub
        plan = (o.get("plans") or {}).get(meta.get("plan")) or {}
        self.record(sh, o["id"], email, via, sub, paid if isinstance(paid, int) and paid > 0 else plan.get("cents"), meta.get("plan"), o["name"],
                    meta.get("computer") == "yes" if o.get("computers") else None)
        return True

    def record(self, sh, oid, email, via, sub, cents, plan, name, computer=None):
        """A payment is written down, once, and the attempt it came from is over, in the same save. So a computer that was set aside is
        counted as promised in the moment it stops being set aside."""
        with self.billing.lock:
            d = self.billing.load()
            key = f"{sh}:{oid}"
            tried, every = d.get("upgrade_open", {}).pop(key, None), [u for k, u in d["upgrades"].items() if k.startswith(key)]
            old, email = d["upgrades"].get(key), (tried or {}).get("email") or email
            if any(u.get("subscription") == sub for u in every) or (old and not old.get("ended")):
                if sub and old and not any(u.get("subscription") in (sub, None) for u in every):  # should never happen. If it does, it must not be silent.
                    print("upgrade " + json.dumps({"at": pay.now_iso(), "offer": oid, "second": sub}), flush=True)
                    if not any(x.get("event") == "second_" + sub for x in d["review"]):
                        d["review"].append({"event": "second_" + sub, "at": pay.now_iso(), "type": "upgrade paid twice", "email": email, "customer": None,
                                            "note": f"Paid twice for {name}. Cancel and refund subscription {sub} in Stripe."})
                elif old and not old.get("subscription") and sub:
                    old["subscription"] = sub
                elif not tried:
                    return
                self.billing.save(d)
                return
            if old:                           # bought again after it ended: the earlier order stays on the list, and so does its computer
                d["upgrades"][f"{key}:{len(every)}"] = old
            d["upgrades"][key] = {"offer": oid, "email": email, "at": pay.now_iso(), "via": via, "subscription": sub, "name": name,
                                  "cents": cents, "plan": plan, "tell": ["upgrade_paid"], **({} if computer is None else {"computer": computer}),
                                  **({"missed": True} if computer is False and (tried or {}).get("missed") else {})}
            d["log"].append({"at": pay.now_iso(), "email": email, "change": f"upgrade paid: {oid}", "via": via})
            self.billing.save(d)
        print("upgrade " + json.dumps({"at": pay.now_iso(), "email": email, "offer": oid, "paid": via}), flush=True)
        self.poke()

    # -- what Stripe says later
    def note(self, event):
        """Called with every verified Stripe event. Writes down a yes that was paid in a tab closed too soon, and an offer that ended.
        It never touches the first order, and a mistake here can't hold up a payment."""
        try:
            return self._note(event)
        except Exception as e:
            print("upgrade " + json.dumps({"note": type(e).__name__}), flush=True)
            return False

    def _note(self, event):
        typ, obj = str(event.get("type", "")), (event.get("data") or {}).get("object") or {}
        if typ in ("checkout.session.completed", "checkout.session.async_payment_succeeded") and obj.get("payment_status") == "paid":
            return self._from(obj.get("metadata"), self.email(obj), "Stripe's page", obj.get("subscription"), obj.get("amount_total"))
        if typ == "checkout.session.expired":  # not needed: without this message the attempt is looked up when its time is up
            key = next((k for k, a in (self.billing.load().get("upgrade_open") or {}).items() if obj.get("id") and a.get("page") == obj["id"]), None)
            if key:
                self._drop(key)
            return bool(key)
        if typ in ("invoice.paid", "invoice.payment_failed"):
            det = obj.get("subscription_details") or (obj.get("parent") or {}).get("subscription_details") or {}
            sub = det.get("subscription") or obj.get("subscription")
            if typ == "invoice.paid" and obj.get("billing_reason") == "subscription_create":
                return self._from(det.get("metadata"), pay.norm(obj.get("customer_email")), "one click", sub, obj.get("amount_paid"))
            if typ == "invoice.payment_failed" and obj.get("billing_reason") == "subscription_cycle":
                return self._mark(sub, "upgrade_payment_failed")
        if typ == "customer.subscription.deleted":
            return self._mark(obj.get("id"), "upgrade_ended", ended=True)
        return False

    def _mark(self, sub, what, ended=False):
        sub = sub.get("id") if isinstance(sub, dict) else sub
        with self.billing.lock:
            d = self.billing.load()
            u = next((u for u in d["upgrades"].values() if sub and u.get("subscription") == sub), None)
            if not u or (ended and u.get("ended")):
                return False
            if ended:
                u["ended"] = pay.now_iso()
            u["tell"] = [x for x in u.get("tell", []) if x != what] + [what]
            self.billing.save(d)
        self.poke()
        return True

    # -- telling the owner
    def poke(self):
        if setting("UPGRADE_HOOK_URL"):
            threading.Thread(target=self.tell, daemon=True).start()

    def tell(self):
        """Send every message that is still waiting. Returns how many got through."""
        url, sent = setting("UPGRADE_HOOK_URL"), 0
        if not url:
            return 0
        with self._turn("tell"):
            for key, u in list(self.billing.load()["upgrades"].items()):
                for what in list(u.get("tell", [])):
                    ok = self.billing.send(url, {"event": what, "email": u.get("email"), "offer": u.get("name"), "offer_sku": u.get("offer"),
                                                 "plan": u.get("plan"), "price": dollars(u["cents"]) if u.get("cents") else "",
                                                 "computer": {True: "yes", False: "no", "back": "no"}.get(u.get("computer"), "")})
                    if not ok:
                        break
                    sent += 1
                    with self.billing.lock:
                        d = self.billing.load()
                        if key in d["upgrades"]:
                            d["upgrades"][key]["tell"] = [x for x in d["upgrades"][key].get("tell", []) if x != what]
                            self.billing.save(d)
        return sent

    def view(self):
        """For the owner's payments page: each offer, on or why not, its computers, and which of its videos are there."""
        d = self.billing.load()
        return [{"offer": o.get("name"), "on": not why, "why": "; ".join(why), **({"computers": self.computers(d, o)} if o.get("computers") else {}),
                 "videos": {n: bool(self.media(n + ".mp4")) for n in cuts(o)}} for o, why in self.check()]

    def give(self, key, on):
        """The owner's button: one order's computer goes back to be promised again, or an order is given one. Nothing else changes the count."""
        with self.billing.lock:
            d = self.billing.load()
            u = d["upgrades"].get(key) if isinstance(key, str) else None
            if not u or "computer" not in u or not isinstance(on, bool) or (u["computer"] is True) == on:
                return False
            u["computer"] = True if on else "back"
            u.pop("missed", None)
            d["log"].append({"at": pay.now_iso(), "email": u.get("email"), "change": "computer given to this order" if on else "computer given back, it can be promised again"})
            self.billing.save(d)
        return True

    def start(self):
        self.fetch_media()
        self.poke()
        threading.Thread(target=self.watch, daemon=True).start()
        if any(setting(o.get("switch", "")).lower() == "on" for o in (config(self.here / "upgrade.json") or {}).get("offers", [])):
            print("upgrade " + json.dumps({"offers": self.view()}), flush=True)

    def watch(self):
        """Attempts left open by a closed tab, a lost answer or a restart are settled even when nobody visits."""
        while True:
            try:
                self.sweep()
            except Exception as e:
                print("upgrade " + json.dumps({"sweep": type(e).__name__}), flush=True)
            time.sleep(30)

    # -- the videos
    def cut(self, o, info):
        """The video for this buyer, or None. The cut that mentions the computer plays only while one is left. Without that cut the plain
        one plays. A cut made for the other price is never used, and the one that says "you just said no" never plays when nobody asked."""
        if info.get("plan") == "without" and not info.get("asked", True):
            return None
        for n in cuts(o, info.get("plan"), bool(info.get("computer"))):
            pic = next((x for x in (n, n.partition("-")[0]) if self.media(x + ".jpg")), None)
            if pic and self.media(n + ".mp4"):
                return n, pic, next((x + "-loop" for x in (n, n.partition("-")[0]) if self.media(x + "-loop.mp4")), None)
        return None

    def media(self, name):
        d = setting("BUILDROOM_DATA_DIR")
        f = Path(d) / "media" / name if d and name in MEDIA else None
        return f if f and f.is_file() else None

    def fetch_media(self, wait=False):
        """Bring the videos onto the data volume in the background, when UPGRADE_MEDIA says where they are. A failure changes nothing for a buyer."""
        try:
            jobs = [(n, u, h) for n, (u, h) in json.loads(setting("UPGRADE_MEDIA") or "{}").items()
                    if n in MEDIA and u.startswith("https://") and re.fullmatch(r"[0-9a-f]{64}", h)]
        except Exception:
            print("upgrade video: UPGRADE_MEDIA can't be read", flush=True)
            return
        if jobs and setting("BUILDROOM_DATA_DIR"):
            t = threading.Thread(target=lambda: [self._fetch(*j) for j in jobs], daemon=True)
            t.start()
            if wait:
                t.join()

    @staticmethod
    def _fetch(name, url, want):
        f = Path(setting("BUILDROOM_DATA_DIR")) / "media" / name
        part = f.with_name(name + ".part")
        try:
            if f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == want:
                return
            f.parent.mkdir(parents=True, exist_ok=True)
            got, size = hashlib.sha256(), 0
            with urllib.request.urlopen(url, timeout=60) as r, part.open("wb") as out:
                while chunk := r.read(262144):
                    size += len(chunk)
                    if size > MAX_MEDIA:
                        raise ValueError("too big")
                    got.update(chunk)
                    out.write(chunk)
            if got.hexdigest() != want:
                raise ValueError("not the expected file")
            part.replace(f)
            print(f"upgrade video: {name} saved, {size} bytes", flush=True)
        except Exception as e:                # never the address: it can carry a key
            print(f"upgrade video: {name} not saved, {type(e).__name__}", flush=True)
            part.unlink(missing_ok=True)

    # -- the pages
    def look(self, word, path):
        """The owner's own copy of a page, before anything is switched on: /upgrade/look/<word>?offer=platinum&plan=with&computer=no. None for a wrong word."""
        want, ask = setting("UPGRADE_LOOK"), lambda k: pay.query_param(path, k)
        if len(want) < 20 or not hmac.compare_digest(want.encode(), str(word).encode()):
            return None
        every = (config(self.here / "upgrade.json") or {}).get("offers", [])
        if ask("offer") == "done":
            return self.page("done", {"got": {o["id"]: {"plan": ask("plan") or "with", "computer": ask("computer") != "no"} for o in every if o["id"] in (ask("got") or every[0]["id"]).split(",")},
                                      "email": "yo***@example.com"}, "", True)
        i = next((i for i, o in enumerate(every) if o["id"] == ask("offer")), 0)
        o = every[i]
        plan = ask("plan") if ask("plan") in o["plans"] else list(o["plans"])[0]
        return self.page("offer", {"offer": o, "plan": plan, "cents": o["plans"][plan]["cents"] or 0, "computer": bool(o.get("computers")) and ask("computer") != "no", "card": "" if ask("card") == "no" else "Visa ending 4242",
                                   "saved": ask("card") != "no", "more": ask("more") != "no" and i + 1 < len(every)}, "", True)

    def page(self, kind, info, sid, look=False):
        """One page for every offer (upgrade.html), filled from that offer's words file. Everything from a words file is escaped."""
        t = (self.here / "upgrade.html").read_text(encoding="utf-8")
        sid = sid if SOURCE.fullmatch(sid or "") else ""
        vals = {"WELCOME": "/welcome?" + (f"session_id={sid}&next=1" if sid else "next=1"), "SID": sid, "EMAIL": info.get("email") or ""}
        keep = {"offer": kind == "offer", "done": kind == "done", "look": bool(look), "gotmail": bool(info.get("email"))}
        if kind == "done":
            rows = []
            for o in (config(self.here / "upgrade.json") or {}).get("offers", []):
                if o.get("id") in info["got"]:
                    rows += [f"<li>{TICK}<span>{esc(k)}</span></li>" for k, _ in pairs(fit(words(self.here / o["words"])[0].get("after a yes", ""), info["got"][o["id"]], ""))]
            parts = {"GOT": "".join(rows)}
        else:
            o = info["offer"]
            w = {k: fit(v, info, dollars(info["cents"])) for k, v in words(self.here / o["words"])[0].items()}
            get = lambda k: w.get(k, "")
            vals.update(CENTS=str(info["cents"]), PRICE=dollars(info["cents"]), OFFER=o["id"], CARD=info.get("card") or "", COMPUTER="true" if info.get("computer") else "false")
            video = self.cut(o, info)
            length = o.get("length") if isinstance(o.get("length"), str) else (o.get("length") or {}).get(video[0] if video else "", "")
            vals.update(VIDEO=video[0] if video else "", PICTURE=video[1] if video else "", LOOP=(video[2] or "") if video else "", LENGTH=length or "")
            keep.update(video=bool(video), loop=bool(video and video[2]), length=bool(length), saved=bool(info.get("saved")),
                        notsaved=not info.get("saved"), cardname=bool(info.get("card")), nocardname=not info.get("card"), vnote=bool(get("video note")), story=bool(get("story")),
                        guarantee=bool(get("guarantee")), week=bool(get("week")), was=bool(get("usual price")))
            parts = {k.upper().replace(" ", "_"): esc(" ".join(get(k).split())) for k in LINES}
            parts["WEEK"] = "".join(f'<li class="{"call" if v.startswith("*") else ""}"><b>{esc(k)}</b><span>' + (
                "<strong>{}</strong>{}".format(*(esc(x.strip()) for x in (v[1:].split("/", 1) + [""])[:2])) if v.startswith("*") else esc(v)) + "</span></li>" for k, v in pairs(get("week")))
            cards = pairs(get("what you get"))
            parts["CARDS"] = "".join(f'<div class="g"><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in cards)
            parts["STACK"] = "".join(f"<li>{TICK}<div><strong>{esc(k)}</strong>{esc(v)}</div></li>" for k, v in pairs(get("order list")))
            parts["ASKS"] = "".join(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>" for k, v in pairs(get("questions")))
            parts["STORY"] = "".join(f"<p>{esc(' '.join(x.split()))}</p>" for x in re.split(r"\n\s*\n", get("story")) if x.strip())
            parts["SMALL_PRINT"] = "".join(f'<p class="fine">{esc(" ".join(x.split()))}</p>' for x in re.split(r"\n\s*\n", get("small print")) if x.strip())
        for name, on in keep.items():
            t = re.sub(r"<!--/?%s-->" % name if on else r"<!--%s-->.*?<!--/%s-->" % (name, name), "", t, flags=re.S)
        t = re.sub(r"<!--(\w+)-->.*?<!--/\1-->", "", t, flags=re.S) if kind == "done" else t
        parts.update({k: esc(v) for k, v in vals.items()})
        return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: parts.get(m[1], ""), t)


TICK = '<svg aria-hidden="true"><use href="#ok"/></svg>'
LINES = ("strip", "headline", "lead", "button", "under the button", "no", "guarantee heading", "guarantee", "guarantee note", "story heading",
         "video note", "order heading", "usual price", "price note", "renewal", "order button", "access")


def pairs(text):
    """Lines like "- Monday | Bring what you're stuck on." as [(Monday, Bring ...)]."""
    return [tuple(y.strip() for y in (x.strip()[2:].split("|", 1) + [""])[:2]) for x in text.splitlines() if x.strip().startswith("- ")]


def cuts(o, plan=None, computer=None):
    """Names of an offer's videos without the ending, best first: all of them, or the ones that are true for one buyer."""
    v = o.get("video") or ""
    if isinstance(v, str):
        return [v] if v else []
    return [v[p][c] for p in v if plan in (None, p) for c in ("computer", "no computer") if c in v[p] and (computer is not False or c == "no computer")]


TAG = re.compile(r"(\s*- )?\[(with|without|computer|no computer|more|last)\]\s*")


def fit(text, info, price):
    """Keep the lines meant for this buyer: [with] and [without] the first offer, [computer] and [no computer] while one is left or not,
    [more] and [last] when a page follows or not. A line can carry more than one: every one of them has to be true."""
    true = {"with": info.get("plan") != "without", "computer": info.get("computer") is True, "more": bool(info.get("more"))}
    true.update({"without": not true["with"], "no computer": not true["computer"], "last": not true["more"]})
    out = []
    for line in text.splitlines():
        ok = True
        while m := TAG.match(line):
            ok = ok and true[m[2]]
            line = (m[1] or "") + line[m.end():]
        if ok:
            out.append(line.replace("{PRICE}", price))
    return "\n".join(out).strip()
