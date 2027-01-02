"""A stand-in for Stripe, for trying the offers after the first order with made-up buyers. Nothing here talks to anyone.

It keeps to the parts of Stripe the offers lean on: the same idempotency key always gives the same answer and never a second charge,
a subscription asked for with error_if_incomplete is not made when its first payment fails, and every payment sends an event."""
import time


class FakeStripe:
    def __init__(self, prices):
        self.prices = {k: {"id": k, "object": "price", "active": True, "currency": "usd", "unit_amount": cents, "product": product,
                           "recurring": {"interval": "year", "interval_count": 1}} for k, (cents, product) in prices.items()}
        self.pages, self.subs, self.answers, self.calls, self.charges, self.events = {}, {}, {}, [], [], []
        self.down = self.slow = False      # down: no answer at all. slow: it does the work, and the answer gets lost on the way
        self.deny = False                  # a key without the right to do this

    # -- a first order, as the live payment links make them
    def first_order(self, sid, who, label="tag_studio_yearly", card="ok", ref=None, age=60):
        brand = {"card": {"brand": "visa", "last4": "4242"}, "type": "card"} if card != "link" else {"type": "link"}
        sub = {"id": "sub_first_" + who, "status": "active", "default_payment_method": None if card == "none" else {"id": "pm_" + card, **brand}}
        self.subs[sub["id"]] = sub
        self.pages[sid] = {"id": sid, "status": "complete", "payment_status": "paid", "created": int(time.time()) - age, "customer": "cus_" + who,
                           "client_reference_id": ref, "metadata": {"offer_sku": "studio_year" if "year" in str(label) else "studio_month", "dashboard": label},
                           "customer_details": {"email": who + "@example.com"}, "subscription": sub}
        return sid

    def get(self, path, params=None):
        if self.down:
            return None
        kind, _, name = path.rpartition("/")
        return (self.prices if kind == "prices" else self.pages if kind == "checkout/sessions" else {}).get(name)

    def post(self, path, p, key=None):
        self.calls.append((path, p, key))
        if self.down:
            return 0, {}
        if self.deny:
            return 403, {"error": {"type": "invalid_request_error", "code": "more_permissions_required"}}
        if key in self.answers:
            return self.answers[key]
        out = self._post(path, p)
        self.answers[key] = out
        if self.slow:
            self.slow = False
            return 0, {}
        return out

    def _post(self, path, p):
        if path == "subscriptions":
            if p["default_payment_method"] in ("pm_declined", "pm_confirm"):
                return 402, {"error": {"type": "card_error", "code": "card_declined" if p["default_payment_method"] == "pm_declined" else "subscription_payment_intent_requires_action"}}
            return 200, self._start(p["customer"], p["items"][0]["price"], p["metadata"])
        if path == "checkout/sessions":
            sid = f"cs_test_offerpage{len(self.pages):04d}"
            self.pages[sid] = {"id": sid, "status": "open", "payment_status": "unpaid", "created": int(time.time()), "customer": p.get("customer"), "metadata": dict(p["metadata"]),
                               "client_reference_id": p.get("client_reference_id"), "customer_details": None, "ask": p, "url": "https://checkout.stripe.test/c/pay/" + sid}
            return 200, self.pages[sid]
        return 404, {}

    def _start(self, cust, price, meta):
        sub = {"id": f"sub_offer{len(self.subs)}", "object": "subscription", "status": "active", "customer": cust, "metadata": dict(meta),
               "items": {"data": [{"price": self.prices[price]}]}}
        self.subs[sub["id"]] = sub
        self.charges.append((cust, self.prices[price]["unit_amount"]))
        self.events.append(("invoice.paid", self.invoice(sub, "subscription_create")))
        return sub

    def invoice(self, sub, why, newer=True):
        who = {"subscription": sub["id"], "metadata": sub["metadata"]}
        price = sub["items"]["data"][0]["price"]
        return {"object": "invoice", "customer": sub["customer"], "customer_email": sub["customer"][4:] + "@example.com", "billing_reason": why, "amount_paid": price["unit_amount"],
                **({"parent": {"subscription_details": who}} if newer else {"subscription_details": who, "subscription": sub["id"]}),
                "lines": {"data": [{"pricing": {"price_details": {"product": price["product"]}}, "period": {"end": int(time.time()) + 365 * 86400}}]}}

    def pay_page(self, url):
        """The buyer fills in Stripe's own page and pays."""
        c = self.pages[url.rsplit("/", 1)[1]]
        p = c["ask"]
        sub = self._start(c["customer"] or "cus_" + p["customer_email"].split("@")[0], p["line_items"][0]["price"], p["subscription_data"]["metadata"])
        c.update(status="complete", payment_status="paid", subscription=sub["id"], customer_details={"email": sub["customer"][4:] + "@example.com"},
                 amount_subtotal=sub["items"]["data"][0]["price"]["unit_amount"])
        self.events.append(("checkout.session.completed", {k: v for k, v in c.items() if k != "ask"}))
        return p["success_url"].replace("{CHECKOUT_SESSION_ID}", c["id"])
