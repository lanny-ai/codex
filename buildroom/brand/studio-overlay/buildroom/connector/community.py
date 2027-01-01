"""The private community follows the payment: a paid, active buyer is let in, and someone who leaves or gets a refund comes out.
Standard library only. It reads billing.json and changes no one's Studio access.

    COMMUNITY_URL       where a buyer opens it: the sign-in page of the client area, set to land in the community. https only.
    COMMUNITY_IN_HOOK   the address of the automation that lets someone in. Keep it private, like a password: whoever has it can use it.
    COMMUNITY_OUT_HOOK  the address of the automation that takes someone out. The same goes for it.
    REFUND_CONTACT      the email address a buyer writes to for their money back. The guarantee shows on the plans page only with it.
    COMMUNITY_TEST      for setting up: a made-up buyer, as "name@example.com 600 240". It works before COMMUNITY_URL is set, so nothing
                        shows to anyone. The server tells the automations "in" and "out" at once (the samples they ask for), then "in" after
                        600 seconds and "out" 240 seconds later, and stops. Only an example.com address works. Take it away afterwards.

Off unless the first three are set. Nobody presses anything: the server works out who should be in, and tells the two automations only about
people whose answer changed. What it told them is kept in billing.json ("door"), so a restart sends nothing twice, a message that did not get
through goes again by itself, and everyone who paid before this was switched on is let in the moment it is."""
import json, os, re, threading, time
from datetime import date, datetime, timezone

from billing import norm, now_iso, post_hook

START = datetime(2027, 1, 11, 8, tzinfo=timezone.utc)   # everyone starts together: Monday, January 11, midnight Pacific
EVERY = 300                                             # seconds between checks when no payment event wakes it
HANDS = 8                                               # messages sent side by side, for a full room buying at once
URL = re.compile(r"https://[A-Za-z0-9.-]+/[^\s\"'<>]*")
EMAIL = re.compile(r"[^\s@\"'<>&]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")


def setting(name):
    return os.environ.get(name, "").strip()


def link(name):
    url = setting(name)
    return url if URL.fullmatch(url) else ""


def on():
    return bool(link("COMMUNITY_URL") and link("COMMUNITY_IN_HOOK") and link("COMMUNITY_OUT_HOOK"))


def before_start(now=None):
    return (now or datetime.now(timezone.utc)) < START


def refund_contact():
    to = setting("REFUND_CONTACT")
    return to if EMAIL.fullmatch(to) else ""


def blocks(page, now=None):
    """Keep or drop the parts of a public page that belong to the program: <!--five-->, <!--prestart--> and <!--guarantee-->."""
    show = {"five": on(), "prestart": on() and before_start(now), "guarantee": bool(refund_contact())}
    for name, keep in show.items():
        gone = ("no" + name) if keep else name
        page = re.sub(r"<!--%s-->.*?<!--/%s-->" % (gone, gone), "", page, flags=re.S)
        page = re.sub(r"<!--/?(?:no)?%s-->" % name, "", page)
    return page.replace("{{REFUND_CONTACT}}", refund_contact()).replace("{{COMMUNITY_URL}}", link("COMMUNITY_URL").replace("&", "&amp;"))


class Door:
    """box: the name of the list in billing.json. people(): every buyer by email, for the name. grace(): days a late renewal still counts,
    the same as for Studio itself."""

    def __init__(self, billing, box, people, grace=lambda: 7, send=post_hook, today=date.today):
        self.billing, self.box, self.people, self.grace, self.send, self.today = billing, box, people, grace, send, today
        self.turn, self.wake, self.thread = threading.Lock(), threading.Event(), None

    def should(self, rec):
        """True when this buyer belongs in the community today. "bought" is set only for a full-price order (bonus_check.Check.note)."""
        if rec.get("money_back") or rec.get("reason") in ("refunded", "disputed"):
            return False
        try:
            left = (date.fromisoformat(rec["paid_through"]) - self.today()).days
        except (KeyError, TypeError, ValueError):
            left = None
        if rec.get("status") == "active":
            return bool(rec.get("bought")) and (left is None or left >= -self.grace())
        was_in = (rec.get("door") or {}).get("told") == "in"      # canceled early: they keep what they paid for
        return was_in and str(rec.get("reason", "")).startswith("subscription cancel") and left is not None and left >= 0

    def state(self, email):
        """For the page after paying: True when this buyer is let in."""
        d = self.billing.load()
        rec = d[self.box].get(norm(email))
        return bool(on() and rec and norm(email) not in d["manual"] and self.should(rec))

    def pending(self):
        d, out = self.billing.load(), []
        for email, rec in d[self.box].items():
            if email in d["manual"]:
                continue                                          # access set by hand stays with the hand
            want, told = "in" if self.should(rec) else "out", (rec.get("door") or {}).get("told")
            if want != (told or "out"):
                out.append((email, want))
        return out

    def _tell(self, email, want, names):
        first, _, last = str(names.get(email) or "").strip().partition(" ")
        ok = False
        try:
            ok = self.send(link("COMMUNITY_IN_HOOK" if want == "in" else "COMMUNITY_OUT_HOOK"),
                           {"email": email, "first_name": first, "last_name": last.strip(), "access": want})
        except Exception:
            pass
        if ok:
            with self.billing.lock:
                d = self.billing.load()
                rec = d[self.box].get(email)
                if rec is not None:
                    rec["door"] = {"told": want, "at": now_iso()}
                    self.billing.save(d)
        print("community " + json.dumps({"at": now_iso(), "email": email, "access": want, "told": bool(ok)}), flush=True)
        return ok

    def sync(self):
        """Tell the automations about everyone whose answer changed. Returns how many got through and how many wait for the next turn."""
        if not on():
            return 0, 0
        with self.turn:
            todo = self.pending()
            names = {norm(e): (m or {}).get("name") for e, m in self.people().items()} if todo else {}
            done = []
            def hand():
                while True:
                    try:
                        email, want = todo.pop(0)
                    except IndexError:
                        return
                    done.append(self._tell(email, want, names))
            hands = [threading.Thread(target=hand, daemon=True) for _ in range(min(HANDS, len(todo)))]
            [h.start() for h in hands]
            [h.join() for h in hands]
            return sum(map(bool, done)), sum(not x for x in done)

    def poke(self):
        """A payment event came in: look now. Never holds up the answer to Stripe."""
        self.wake.set()

    def rehearse(self, sleep=time.sleep):
        """Send a made-up buyer through the automations that are set, so they can be set up and seen working before any buyer depends on them."""
        m = re.fullmatch(r"([a-z0-9.+-]{1,40}@example\.com) (\d{1,4}) (\d{1,4})", setting("COMMUNITY_TEST"))
        if not m or setting("COMMUNITY_URL"):
            return 0
        sent = 0
        for pause, want in ((2, "in"), (2, "out"), (int(m[2]), "in"), (int(m[3]), "out")):
            sleep(pause)
            url = link("COMMUNITY_IN_HOOK" if want == "in" else "COMMUNITY_OUT_HOOK")
            if url:
                ok = self.send(url, {"email": m[1], "first_name": "Pat", "last_name": "Testbuyer", "access": want})
                print("community " + json.dumps({"at": now_iso(), "test": want, "told": bool(ok)}), flush=True)
                sent += 1
        return sent

    def start(self):
        if setting("COMMUNITY_TEST"):
            threading.Thread(target=self.rehearse, daemon=True).start()
        if on() and not self.thread:
            self.wake.set()                                       # everyone who paid before this was on
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()

    def _run(self):
        while True:
            self.wake.wait(EVERY)
            self.wake.clear()
            try:
                self.sync()
            except Exception as e:
                print("community " + json.dumps({"error": type(e).__name__}), flush=True)
            time.sleep(0.2)
