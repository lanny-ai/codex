"""The checks for the offers a buyer sees once after the first order (upsells.py). run_tests.py calls run() with its own helpers.
Made-up buyers, and a stand-in for Stripe (fake_stripe.py). Nothing here talks to anyone."""


def run(helpers, session):
    globals().update({k: v for k, v in helpers.items() if not k.startswith("__")})  # the brand build renames some of its helpers, so the order maker comes by hand
    # ---- the offers after the first order (upsells.py), with a stand-in for Stripe ------------
    import upsells
    from fake_stripe import FakeStripe
    check("upgrade: the form encoding Stripe needs", billing.stripe_form({"a": 1, "m": {"k": "v"}, "l": [{"p": {"q": 2}}], "t": True, "n": None})
          == [("a", "1"), ("m[k]", "v"), ("l[0][p][q]", "2"), ("t", "true")])
    ukeys = ("UPGRADE_BUILD_ROOM", "UPGRADE_PLATINUM", "UPGRADE_PRICE_BUILD_ROOM", "UPGRADE_PRICE_PLATINUM_WITH", "UPGRADE_PRICE_PLATINUM_WITHOUT", "UPGRADE_HOOK_URL", "UPGRADE_LOOK", "UPGRADE_MEDIA", "UPGRADE_COMPUTERS",
             "STRIPE_API_KEY", "BUILDROOM_BILLING_MODE", "BUILDROOM_BILLING_PROVISION", "BUILDROOM_CHECKOUT_SKUS", "BUILDROOM_STRIPE_PRODUCTS", "BUILDROOM_EVENT_FILE_URL", "BONUS_SKUS", "BONUS_PRICES",
             "COMMUNITY_URL", "COMMUNITY_IN_HOOK", "COMMUNITY_OUT_HOOK", "COMMUNITY_TEST")
    ukeep, ureal = {k: os.environ.get(k) for k in ukeys}, (papp.billing.fetch, papp.billing.post, papp.billing.send, papp.door.send, papp.upsells.here)
    try:
        for k in ukeys:
            os.environ.pop(k, None)
        os.environ.update(BUILDROOM_BILLING_MODE="enforce", BUILDROOM_BILLING_PROVISION="on", BUILDROOM_CHECKOUT_SKUS="studio_month:31,studio_year:365", BUILDROOM_STRIPE_PRODUCTS="prod_BR,prod_BR2",
                          BUILDROOM_EVENT_FILE_URL="https://event.example.test/my-file", BONUS_SKUS="all", BONUS_PRICES="12700,99700", COMMUNITY_URL="https://club.example.test/in",
                          COMMUNITY_IN_HOOK="https://crm.example.test/in", COMMUNITY_OUT_HOOK="https://crm.example.test/out")
        fs = FakeStripe({"price_testroom1": (199700, "prod_room"), "price_testplatwith": (699700, "prod_plat"), "price_testplatwithout": (899700, "prod_plat"), "price_testfirst": (199700, "prod_BR")})
        papp.billing.fetch, papp.billing.post = fs.get, fs.post
        door_told, owner = [], []
        papp.door.send = lambda url, body: (door_told.append((url.rsplit("/", 1)[1], body["email"])), True)[1]
        owner_up = [True]
        papp.billing.send = lambda url, body: (owner.append((url, dict(body))), owner_up[0])[1] if url.endswith("/owner") else True
        # a copy of the words and prices, so Platinum can be tried before its real words and prices are in
        ucopy = tmp / "upsell-files"
        ucopy.mkdir()
        for f in ("upgrade.html", "upgrade.json", "upgrade-first.md", "upgrade-platinum.md"):
            (ucopy / f).write_text((CON / f).read_text())
        ups, ahead = papp.upsells, [0]
        ups.clock = fs.clock = lambda: time.time() + ahead[0]   # a test can move the clock on
        ups.here = ucopy
        ujson = json.loads((ucopy / "upgrade.json").read_text())

        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        nr = urllib.request.build_opener(NoRedirect)

        def go(path):
            """Like a browser: follow every redirect on this server. Returns (the last address, the page)."""
            for _ in range(6):
                try:
                    with nr.open(bp + path, timeout=10) as r:
                        return path, r.read().decode()
                except urllib.error.HTTPError as e:
                    path = e.headers.get("Location") or ""
                    if not path:
                        return path, ""
            return path, ""

        def sees(path):
            """Which page a buyer is on: room, platinum with or without the first offer, done, or welcome."""
            at, h = go(path)
            if at.startswith("/welcome?session_id=cs_") and at.endswith("&next=1"):
                return "welcome"
            return "room" if "OFFER='build_room'" in h else ("platinum with" if "CENTS:699700" in h else "platinum without") if "OFFER='platinum'" in h else "done" if "All of it is yours" in h else at

        def deliver():
            while fs.events:
                typ, obj = fs.events.pop(0)
                hook(ev(typ, obj))

        def first(who, label="tag_studio_yearly", cents=99700, **kw):
            """Someone pays for the first order on a live payment link, and Stripe tells this server."""
            sid = fs.first_order("cs_test_u" + who.ljust(12, "x"), who, label, **kw)
            o = session(who + "@example.com", sid=sid, cust="cus_" + who, name="Pat Buyer")
            o["metadata"], o["amount_subtotal"] = dict(fs.pages[sid]["metadata"]), cents
            hook(ev("checkout.session.completed", o))
            return sid, "/welcome?session_id=" + sid

        def press(sid, offer="build_room", cents=199700, computer=None):
            return post(bp + "/upgrade/buy", {"session_id": sid, "offer": offer, "cents": cents, **({} if computer is None else {"computer": computer})})[1]

        def no(sid, offer="build_room"):
            return post(bp + "/upgrade/decline", {"session_id": sid, "offer": offer})[0]

        def whole(who, sid):
            """Everything the first order paid for: the link, the event file, and the community."""
            papp.door.sync()
            c = claim(sid)
            return c.get("state") in ("ok", "sent") and "/my-file#1." in c.get("file", "") and c.get("community") is True and ("in", who + "@example.com") in door_told and ("out", who + "@example.com") not in door_told
        ups_rec = lambda who: [u for u in json.loads((pdata / "billing.json").read_text())["upgrades"].values() if u["email"] == who + "@example.com"]  # noqa: E731

        # both off
        sid, land = first("off")
        check("upgrade, both off: a buyer goes straight to their welcome page, and the offer's address leads there too",
              go(land)[0] == land and sees("/upgrade?session_id=" + sid) == "welcome" and whole("off", sid))
        os.environ.update(UPGRADE_BUILD_ROOM="on", STRIPE_API_KEY="rk_test_upgrade")
        check("upgrade: switched on with no Stripe price it stays off, and the owner's page says why", go(land)[0] == land and "no Stripe price id" in ups.view()[0]["why"])
        bads = {"price_testplatwith": "not the one on the page", "price_testfirst": "opens the first order's access", "price_testnothere": "could not be asked"}
        why = {}
        for pid in bads:
            os.environ["UPGRADE_PRICE_BUILD_ROOM"] = pid
            why[pid] = ups.view()[0]["why"] if go(land)[0] == land else "shown"
        check("upgrade: a Stripe price with another amount, on the first order's product, or that can't be read keeps it off", all(w in why[k] for k, w in bads.items()), why)
        os.environ["UPGRADE_PRICE_BUILD_ROOM"] = "price_testroom1"
        os.environ["BUILDROOM_CHECKOUT_SKUS"] += ",build_room_year:365"
        check("upgrade: an offer whose label also opens the first order's access is never shown", go(land)[0] == land and "label also opens" in ups.view()[0]["why"])
        os.environ["BUILDROOM_CHECKOUT_SKUS"] = "studio_month:31,studio_year:365"

        # the Build Room alone, Platinum off
        sid, land = first("yearly", ref="partner-jc")
        at, h = go(land)
        check("upgrade, yearly buyer: the Build Room comes before the welcome page", sees(land) == "room" and at == "/upgrade?session_id=" + sid)
        check("upgrade page: the words Lanny approved", all(w.replace("'", "&#x27;") in h for w in (
            "You've got the fish. Want to learn to fish?", "Yes, add the Build Room for $1,997", "$1,997 today for one year. Renews each year at $1,997 until you cancel. In 2027, the Build Room is $5,000 a year.",
            "No thanks. Keep going", "You'll double your ROI, or we'll triple your time in the program.", "This one gives you more time, not a refund. Your 30-day money-back guarantee is for 5 Minutes to Freedom.",
            "You're charged $1,997 today, then $1,997 each year until you cancel. To cancel, email lanny@aimomentumlabs.com before your renewal date.", "You need your own active $47 a month account. Texts, calls and emails are extra.")))
        check("upgrade page: says which card is charged, and promises no page that isn't coming", "<b>Visa ending 4242</b>, the card you just used" in h and "one more page" not in h and "You go straight to your welcome page." in h and "Platinum" not in h)
        check("upgrade page: no long dashes, no leftover marks, no video until there is one", not re.search("[\u2013\u2014]|TODO|\\{\\{|<!--", h) and "<video" not in h)
        check("upgrade page: its own way out works without any script", f'href="/welcome?session_id={sid}&amp;next=1"' in h and go(f"/welcome?session_id={sid}&next=1")[0].endswith("next=1"))
        r = press(sid)
        asks = [c for c in fs.calls if c[0] == "subscriptions"]
        a = asks[-1][1]
        check("upgrade, yes: one press starts one yearly subscription on the card they just used", r == {"state": "paid"} and fs.charges == [("cus_yearly", 199700)] and a["customer"] == "cus_yearly"
              and a["items"] == [{"price": "price_testroom1"}] and a["default_payment_method"] == "pm_ok" and a["payment_behavior"] == "error_if_incomplete" and a["off_session"] is True and asks[-1][2], (r, a))
        check("upgrade, yes: it carries its labels and the partner who sent them", a["metadata"]["offer_sku"] == "build_room_year" and a["metadata"]["dashboard"] == "tag_build_room_yearly" and a["metadata"]["partner"] == "partner-jc", a["metadata"])
        check("upgrade, yes: a page that says what they have, then the welcome page", sees("/upgrade?session_id=" + sid) == "done" and "The Build Room: added" in go("/upgrade?session_id=" + sid)[1] and "Platinum" not in go("/upgrade?session_id=" + sid)[1] and "ye***@example.com" in go("/upgrade?session_id=" + sid)[1])
        n = len(fs.charges)
        deliver()
        check("upgrade: pressed again, and Stripe's own message about it: still one charge, written down once", press(sid) == {"state": "paid"} and len(fs.charges) == n and len(ups_rec("yearly")) == 1)
        check("upgrade: nothing about the first order was touched", not any(c[0].startswith("subscriptions/") for c in fs.calls) and fs.subs["sub_first_yearly"]["status"] == "active" and whole("yearly", sid))
        stored = (pdata / "billing.json").read_text()
        check("upgrade: written down without a card number, a key or the order's address", "4242" not in json.dumps(ups_rec("yearly")) and sid not in stored and "rk_test" not in stored)
        bv = json.loads(urllib.request.urlopen(urllib.request.Request(bp + "/admin/billing", headers={"Authorization": "Bearer " + akey})).read())
        check("upgrade: the owner's payments page lists it, and says which offers are on", bv["upgrades"][0]["email"] == "yearly@example.com" and [o["on"] for o in bv["offers"]] == [True, False] and "switched off" in bv["offers"][1]["why"], bv["offers"])

        sid, land = first("month", "tag_studio_monthly", 12700)
        check("upgrade, monthly buyer: sees it, says no, and goes on to everything they paid for", sees(land) == "room" and no(sid) == 200 and sees(land) == "welcome" and whole("month", sid))
        check("upgrade: after a no it does not come back, and can't be bought by an old page", sees(land) == "welcome" and press(sid) == {"state": "on"} and len(fs.charges) == n)

        # who never sees it
        ids = [first("old", "", 4700), first("trial", "", 100), first("late", age=73 * 3600)]
        check("upgrade: older, cheaper plans, a $1 start and a purchase over three days old go straight on", [sees(l) for _, l in ids] == ["welcome"] * 3 and len(fs.charges) == n and press(ids[0][0]) == {"state": "on"})
        check("upgrade: an unknown or odd order number goes straight on, and is not echoed", sees("/welcome?session_id=cs_test_nobody1234") == "welcome" and go("/welcome?session_id=cs_x%0d%0aSet-Cookie:a")[0].startswith("/welcome?session_id=cs_x%0d")
              and go("/upgrade?session_id=cs_x%0d%0aSet-Cookie:a")[0] == "/welcome?next=1" and go("/upgrade")[0] == "/welcome?next=1")

        # the card does not go through
        sid, land = first("declined", card="declined", ref="partner-bt")
        sees(land)
        r = press(sid)
        p = fs.pages[r.get("url", "/").rsplit("/", 1)[1]]["ask"]
        check("upgrade, declined card: nothing was started, and Stripe's own page opens for the same yearly price", r["state"] == "checkout" and len(fs.charges) == n and p["mode"] == "subscription" and p["line_items"] == [{"price": "price_testroom1", "quantity": 1}]
              and p["customer"] == "cus_declined" and p["client_reference_id"] == "partner-bt" and p["subscription_data"]["metadata"]["after_purchase"] and 1800 <= p["expires_at"] - time.time() <= 86400, p)
        check("upgrade, declined card: pressed again it is the same page, not a second one", press(sid).get("url") == r["url"])
        check("upgrade, declined card: back without paying, the offer and the way out are still there", sees(p["cancel_url"].split(".test", 1)[1]) == "room" and no(sid) == 200 and sees(land) == "welcome" and whole("declined", sid))
        sid, land = first("confirm", card="confirm")
        sees(land)
        back = fs.pay_page(press(sid)["url"]).split(".test", 1)[1]
        check("upgrade, the bank wants a confirmation: paid on Stripe's page, back here, written down once", sees(back) == "done" and (deliver() or True) and len(ups_rec("confirm")) == 1 and len(fs.charges) == n + 1 and whole("confirm", sid))
        sid, land = first("nocard", card="none")
        h = go(land)[1]
        fs.pay_page(press(sid)["url"])
        deliver()   # they closed the tab on Stripe's thank-you, so only Stripe's message arrives
        check("upgrade, no card on file: the page says so, and a payment whose tab was closed is still written down", "secure page" in h and "ending 4242" not in h and len(ups_rec("nocard")) == 1 and sees(land) == "done" and press(sid) == {"state": "paid"} and len(fs.charges) == n + 2)
        sid, land = first("link", card="link")
        check("upgrade: paid with something that isn't a card, no card number is made up", "the payment method you just used" in go(land)[1] and press(sid) == {"state": "paid"})
        n = len(fs.charges)

        # double tap, closed tab, Stripe not answering
        sid, land = first("double")
        sees(land)
        got = []
        taps = [threading.Thread(target=lambda: got.append(press(sid))) for _ in range(6)]
        [t.start() for t in taps]
        [t.join() for t in taps]
        check("upgrade, double tap: six presses at once are one charge", got == [{"state": "paid"}] * 6 and len(fs.charges) == n + 1 and len(ups_rec("double")) == 1, got)
        sid, land = first("closed")
        r1 = (sees(land), sees(land))
        uh = billing.session_hash(sid)
        uj = json.loads((pdata / "billing.json").read_text())
        uj["upgrade_seen"][uh]["build_room"]["at"] -= 31 * 60
        (pdata / "billing.json").write_text(json.dumps(uj))
        check("upgrade, tab closed: back within half an hour it is still there, later the way is free", r1 == ("room", "room") and sees(land) == "welcome" and whole("closed", sid))
        sid, land = first("lost")
        sees(land)
        fs.slow = True
        check("upgrade: the payment went through but the answer got lost: asked again with the same key, one charge", press(sid) == {"state": "paid"} and len(fs.charges) == n + 2)
        sid, land = first("down")
        sees(land)
        fs.down = True
        r = press(sid)
        check("upgrade, Stripe not answering: the buyer isn't told it failed or went through, and is told a second press is safe", r["state"] == "error" and "don't know yet" in r["message"] and "can't be charged twice" in r["message"])
        sid2, land2 = first("down2")
        ups.sources.clear()
        check("upgrade, Stripe not answering: a new buyer goes straight to the welcome page", sees(land2) == "welcome" and whole("down2", sid2))
        fs.down = False
        fs.deny = True
        fs.answers.clear()
        r = press(sid)
        fs.deny = False
        check("upgrade: a key that may not do this: nothing charged, and the buyer is told so", r["state"] == "error" and "nothing was charged" in r["message"] and len(fs.charges) == n + 2)
        check("upgrade: a page with an old price on it can't charge another one", press(sid, cents=100) == {"state": "changed"} and len(fs.charges) == n + 2)
        real_step = ups.step
        ups.step = lambda *a: 1 / 0
        check("upgrade: if the page itself breaks, the buyer lands on the welcome page", sees(land) == "welcome")
        ups.step = real_step

        # kept apart, both ways
        sub_of = lambda who: fs.subs[ups_rec(who)[0]["subscription"]]  # noqa: E731
        os.environ["UPGRADE_HOOK_URL"] = "https://crm.example.test/owner"
        before = dict(brec("yearly@example.com"))
        s = sub_of("yearly")
        hook(ev("invoice.payment_failed", fs.invoice(s, "subscription_cycle")))
        hook(ev("customer.subscription.updated", {**s, "status": "past_due"}))
        hook(ev("charge.refunded", {"object": "charge", "id": "ch_room", "customer": "cus_yearly", "amount": 199700, "amount_refunded": 199700, "refunded": True, "description": "Subscription creation", "billing_details": {"email": "yearly@example.com"}}))
        hook(ev("customer.subscription.deleted", {**s, "status": "canceled"}))
        sid = "cs_test_u" + "yearly".ljust(12, "x")
        check("kept apart: a failed renewal, a refund and a cancel of the Build Room leave the first order's access, file and community alone",
              {k: v for k, v in brec("yearly@example.com").items() if k not in ("updated", "last")} == {k: v for k, v in before.items() if k not in ("updated", "last")} and whole("yearly", sid) and claim(sid, True).get("state") == "ok", (before, brec("yearly@example.com")))
        check("kept apart: the owner hears the Build Room ended, and the record says so", wait_for(lambda: [b["event"] for _, b in owner if b["email"] == "yearly@example.com"] == ["upgrade_paid", "upgrade_payment_failed", "upgrade_ended"])
              and ups_rec("yearly")[0].get("ended"), owner)
        hook(ev("customer.subscription.deleted", {"object": "subscription", "id": "sub_first_double", "customer": "cus_double", "status": "canceled", "items": sub("x")["items"]}))
        check("kept apart, the other way: canceling the first order stops its access and leaves the Build Room as it was", brec("double@example.com").get("status") == "lapsed" and not ups_rec("double")[0].get("ended") and sub_of("double")["status"] == "active"
              and not any(b["event"] == "upgrade_ended" and b["email"] == "double@example.com" for _, b in owner))
        hook(ev("invoice.paid", fs.invoice(sub_of("double"), "subscription_cycle")))
        check("kept apart, the other way: a Build Room payment does not open the first order again", brec("double@example.com").get("status") == "lapsed")

        # Platinum after it
        os.environ.update(UPGRADE_PLATINUM="on", UPGRADE_PRICE_PLATINUM_WITH="price_testplatwith", UPGRADE_PRICE_PLATINUM_WITHOUT="price_testplatwithout")
        os.environ["UPGRADE_COMPUTERS"] = "50"
        real_words = (ucopy / "upgrade-platinum.md").read_text()
        (ucopy / "upgrade-platinum.md").write_text(real_words.replace("You've got the start. Platinum is the rest.", "TODO"))
        sid, land = first("half")
        check("platinum, switched on with a part still to write: skipped, and no page mentions it", sees(land) == "room" and "latinum" not in go(land)[1] and no(sid) == 200 and sees(land) == "welcome" and "words still missing: headline" in ups.view()[1]["why"])
        (ucopy / "upgrade-platinum.md").write_text(real_words.replace("[with] The Build Room is yours. So is 5 Minutes to Freedom.", ""))
        check("platinum: a part that is empty for one kind of buyer keeps it off, and the owner's page says for whom", "strip (with, computer)" in ups.view()[1]["why"], ups.view()[1]["why"])
        ujson["offers"][1]["plans"]["with"]["cents"] = None
        (ucopy / "upgrade.json").write_text(json.dumps(ujson))
        check("platinum: no price, no page", "no price is set (with)" in ups.view()[1]["why"])
        ujson["offers"][1]["plans"]["with"]["cents"] = 699700
        (ucopy / "upgrade.json").write_text(json.dumps(ujson))
        (ucopy / "upgrade-platinum.md").write_text(real_words.replace("## what you get\n", "## what you get\n- A call | With <b>owners</b>.\n"))
        check("platinum: with its words and prices in, it is on", [o["on"] for o in ups.view()] == [True, True], ups.view())

        def walk(who, a, b, **kw):
            """Answer both pages. Returns what the buyer saw."""
            sid, land = first(who, **kw)
            saw = [sees(land)]
            for offer, yes in (("build_room", a), ("platinum", b)):
                cents = 199700 if offer == "build_room" else 699700 if "with" == saw[-1].split()[-1] else 899700
                press(sid, offer, cents) if yes else no(sid, offer)
                saw.append(sees("/upgrade?session_id=" + sid))
            deliver()
            return saw, [c[1] for c in fs.charges if c[0] == "cus_" + who], whole(who, sid) and (sees(land) in ("welcome", "done"))
        for who, a, b, saw, paid in (("yy", 1, 1, ["room", "platinum with", "done"], [199700, 699700]), ("yn", 1, 0, ["room", "platinum with", "done"], [199700]),
                                     ("ny", 0, 1, ["room", "platinum without", "done"], [899700]), ("nn", 0, 0, ["room", "platinum without", "welcome"], [])):
            got = walk(who, a, b)
            check(f"both offers, {'yes' if a else 'no'} then {'yes' if b else 'no'}: the right pages, the right charges, and everything they paid for first", got == (saw, paid, True), got)
        sid, land = first("words")
        h = go(land)[1]
        press(sid)
        h2 = go(land)[1]
        check("both offers: the first page now says one more is coming, and Platinum knows they took the Build Room", "You see one more page, then your welcome page." in h and "The Build Room is yours. So is 5 Minutes to Freedom." in h2 and "You just added it." in h2 and "with the Build Room included" not in h2)
        check("platinum page: its words can't break the page", "With &lt;b&gt;owners&lt;/b&gt;." in h2 and "Yes, add Platinum for $6,997" in h2 and not re.search("[\u2013\u2014]|<!--|\\[with|\\[no comp|\\[comp", h2) and "TODO" not in h2 and "{PRICE}" not in h2)
        check("both offers: the finish lists only what they took", "Platinum: added" not in (no(sid, "platinum"), go(land)[1])[1] and "The Build Room: added" in go(land)[1])
        sid, land = first("platconfirm", card="confirm")
        no(sid) if sees(land) == "room" else None
        sees(land)
        back = fs.pay_page(press(sid, "platinum", 899700)["url"]).split(".test", 1)[1]
        check("platinum, the bank wants a confirmation: paid on Stripe's page and written down", sees(back) == "done" and [u["offer"] for u in ups_rec("platconfirm")] == ["platinum"] and whole("platconfirm", sid))
        check("platinum: a page opened before the Build Room was added can't charge the other price", (lambda s_: (sees(s_[1]), press(s_[0]), press(s_[0], "platinum", 899700)))(first("swap"))[2]["state"] == "changed")
        os.environ["UPGRADE_BUILD_ROOM"] = "off"
        sid, land = first("platonly")
        check("platinum alone: it is the first page, at the price without the Build Room", sees(land) == "platinum without" and no(sid, "platinum") == 200 and sees(land) == "welcome" and whole("platonly", sid))
        os.environ["UPGRADE_BUILD_ROOM"] = "on"

        computers(locals())

        # a full room, the owner's messages, the owner's copy, the videos
        room = [first(f"full{i:02d}") for i in range(40)]
        n, got = len(fs.charges), []
        ths = [threading.Thread(target=lambda x=x: got.append((sees(x[1]), press(x[0])["state"], press(x[0])["state"]))) for x in room]
        papp.join.hits.clear()
        lim, papp.join.limited = papp.join.limited, lambda *a, **k: False
        [t.start() for t in ths]
        [t.join() for t in ths]
        papp.join.limited = lim
        check("upgrade: forty buyers at once, each pressing twice, are forty charges", got == [("room", "paid", "paid")] * 40 and len(fs.charges) == n + 40, (len(got), len(fs.charges) - n))
        owner_up[0] = False
        del owner[:]
        sid, land = first("hook")
        sees(land)
        press(sid)
        wait_for(lambda: any(b["email"] == "hook@example.com" for _, b in owner))
        owner_up[0] = True
        wait_for(lambda: not ups._turn("tell").locked())
        ups.tell()
        mine = [b for _, b in owner if b["email"] == "hook@example.com"]
        check("upgrade: the owner's message goes again until it gets through, then never again", len(mine) >= 2 and mine[-1]["event"] == "upgrade_paid" and mine[-1]["price"] == "$1,997" and ups_rec("hook")[0]["tell"] == [] and ups.tell() == 0, mine)
        os.environ["UPGRADE_LOOK"] = "a-long-word-only-the-owner-has"
        look = lambda q="", w="a-long-word-only-the-owner-has": go("/upgrade/look/" + w + q)[1]  # noqa: E731
        check("upgrade: the owner's copy opens with the right word only, shows each page, and can't charge", "LOOK=true" in look() and "CENTS:699700" in look("?offer=platinum&plan=with") and "All of it is yours" in look("?offer=done") and "SID=''" in look() and look(w="wrong-word-wrong-word-x") == "", [look()[:80], "LOOK=true" in look(), "CENTS:699700" in look("?offer=platinum&plan=with"), "All of it is yours" in look("?offer=done"), "SID=''" in look(), look(w="wrong-word-wrong-word-x")[:80]])
        (pdata / "media").mkdir(exist_ok=True)
        import hashlib as _hl
        src = tmp / "film.mp4"
        src.write_bytes(b"film" * 50)
        real_open = upsells.urllib.request.urlopen
        upsells.urllib.request.urlopen = lambda url, timeout=0: src.open("rb")
        os.environ["UPGRADE_MEDIA"] = json.dumps({"upgrade.mp4": ["https://files.example.test/a", _hl.sha256(src.read_bytes()).hexdigest()], "upgrade.jpg": ["https://files.example.test/b", "0" * 64], "nope.exe": ["https://files.example.test/c", "0" * 64]})
        ups.fetch_media(wait=True)
        upsells.urllib.request.urlopen = real_open
        have = sorted(x.name for x in (pdata / "media").iterdir())
        h = look()
        (pdata / "media" / "upgrade.jpg").write_bytes(b"jpg")
        check("upgrade video: fetched only when it is the expected file, and shown only once both the video and its picture are there", have == ["upgrade.mp4"] and "<video" not in h and 'src="/media/upgrade.mp4"' in look() and "-loop.mp4" not in look(), have)
        for f in ("upgrade.mp4", "upgrade.jpg"):
            (pdata / "media" / f).unlink()
        ups.here = CON
        check("upgrade, as shipped: both offers' words are complete, and the prices are the ones Lanny said", [upsells.words(CON / f)[1] for f in ("upgrade-first.md", "upgrade-platinum.md")] == [[], []]
              and [[p["cents"] for p in o["plans"].values()] for o in upsells.config()["offers"]] == [[199700], [699700, 899700]] and upsells.config()["offers"][1]["computers"]["count"] == 3)
    finally:
        papp.billing.fetch, papp.billing.post, papp.billing.send, papp.door.send, papp.upsells.here = ureal
        papp.upsells.clock = time.time
        for k, v in ukeep.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        papp.join.hits.clear()


def computers(here):
    """The last few computers: never promised twice, never lost, and always true on the page before anyone pays."""
    globals().update({k: here[k] for k in ("ups", "fs", "ahead", "go", "sees", "deliver", "first", "press", "no", "whole", "ups_rec", "owner", "ucopy", "upsells")})
    lim, papp.join.limited = papp.join.limited, lambda *a, **k: False
    try:
        _computers()
    finally:
        papp.join.limited = lim
        ahead[0], fs.pause = 0, 0
        os.environ["UPGRADE_COMPUTERS"] = "50"


def _computers():
    P = lambda sid, computer=True, cents=899700: press(sid, "platinum", cents, computer)  # noqa: E731
    disk = lambda: json.loads((pdata / "billing.json").read_text())  # noqa: E731
    plat = lambda who: [u for u in ups_rec(who) if u["offer"] == "platinum"]  # noqa: E731
    count = lambda: ups.view()[1]["computers"]  # noqa: E731
    paid = lambda who: [c[1] for c in fs.charges if c[0] == "cus_" + who]  # noqa: E731
    asks = lambda sid: post(bp + "/upgrade/offer", {"session_id": sid, "offer": "platinum", "computer": True})[1]  # noqa: E731
    admin = lambda body: post(bp + "/admin/billing", body, akey)  # noqa: E731

    def stock(n):
        """Exactly n left from here on."""
        c = count()
        os.environ["UPGRADE_COMPUTERS"] = str(c["promised"] + c["held"] + n)

    def at_platinum(who, yes=False, **kw):
        sid, land = first(who, **kw)
        sees(land)
        press(sid) if yes else no(sid)
        return sid, go("/upgrade?session_id=" + sid)[1]
    shows = lambda h: ("COMPUTER:true" in h, "included for the first three people" in h, "A Mac mini of your own, with at least 16 GB" in h)  # noqa: E731
    WITH, GONE = (True, True, False), (False, False, True)
    del os.environ["UPGRADE_COMPUTERS"]
    check("computers: the number in the file counts when there is no setting", count()["start"] == 3)
    os.environ["UPGRADE_COMPUTERS"] = "three"
    check("computers: a setting that isn't a number promises nobody anything", count()["start"] == 0 and count()["left"] == 0)

    # first, second, third, fourth, at both prices
    stock(3)
    saw = []
    for who, yes in (("comp1", True), ("comp2", False), ("comp3", True), ("comp4", False)):
        sid, h = at_platinum(who, yes)
        saw.append((shows(h), P(sid, shows(h)[0], 699700 if yes else 899700)["state"], plat(who)[0]["computer"], paid(who)[-1]))
    check("computers: the first three are promised one, both prices together, and the fourth sees and gets the words without it",
          saw == [(WITH, "paid", True, 699700), (WITH, "paid", True, 899700), (WITH, "paid", True, 699700), (GONE, "paid", False, 899700)] and count()["left"] == 0, saw)
    done = go("/upgrade?session_id=cs_test_u" + "comp2".ljust(12, "x"))[1], go("/upgrade?session_id=cs_test_u" + "comp4".ljust(12, "x"))[1]
    check("computers: the page after a yes says it only to those who were promised one", "Your Mac mini: included" in done[0] and "included with Platinum" in done[0] and "Mac mini" not in done[1] and "Platinum: added" in done[1])
    sub = lambda who: fs.subs[plat(who)[0]["subscription"]]  # noqa: E731
    ask = [c[1] for c in fs.calls if c[0] == "subscriptions" and c[1]["customer"] in ("cus_comp3", "cus_comp4") and c[1]["metadata"]["offer_sku"] == "platinum_year"]
    check("computers: the order in Stripe says it too", [a["metadata"]["computer"] for a in ask] == ["yes", "no"] and ask[0]["description"].endswith(", Mac mini included") and "Mac mini" not in ask[1]["description"], ask)
    wait_for(lambda: {b["email"]: b["computer"] for _, b in owner if b["offer_sku"] == "platinum"}.get("comp4@example.com") == "no")
    told = {b["email"]: b["computer"] for _, b in owner if b["offer_sku"] == "platinum"}
    check("computers: the message to the owner says who was promised one", told.get("comp1@example.com") == "yes" and told.get("comp4@example.com") == "no", told)

    # a page left open
    stock(1)
    (a, ha), (b, hb) = at_platinum("open1"), at_platinum("open2")
    r0, r1, n = asks(b), P(a), len(fs.charges)
    r2, r3 = asks(b), P(b)
    check("computers, page left open when the last one goes: the open page hears it, and a press charges nothing", shows(hb) == WITH and r0 == {"state": "same"} and r1 == {"state": "paid"} and r2 == {"state": "changed", "computer": False}
          and r3 == {"state": "changed", "computer": False} and len(fs.charges) == n and plat("open2") == [], (r0, r1, r2, r3))
    h = go("/upgrade?session_id=" + b)[1]
    check("computers: the page then shows the new terms, and a fresh press is one charge with no promise", shows(h) == GONE and P(b, False) == {"state": "paid"} and paid("open2") == [899700] and plat("open2")[0]["computer"] is False)
    check("computers: a page from before this was built, which says nothing of what it showed, is not charged without one", (lambda s: P(s, None))(at_platinum("oldpage")[0]) == {"state": "changed", "computer": False} and paid("oldpage") == [])
    stock(1)
    (a, ha), (b, hb) = at_platinum("late1"), at_platinum("late2")
    P(a)
    d = disk()
    d["upgrade_seen"][billing.session_hash(b)]["platinum"]["at"] -= 3600
    (pdata / "billing.json").write_text(json.dumps(d))
    check("computers: someone who watched for an hour still gets the new page, not the door", P(b)["state"] == "changed" and sees("/upgrade?session_id=" + b) == "platinum without")
    check("computers: the answer to an open page is never kept by a browser", urllib.request.urlopen(urllib.request.Request(bp + "/upgrade/offer", data=b"{}", headers={"Content-Type": "application/json"})).headers["Cache-Control"].startswith("no-store"))

    # two at once, ten at once
    for many in (2, 10):
        stock(1)
        ids = [at_platinum(f"rush{many}x{i}")[0] for i in range(many)]
        got, n, fs.pause = [], len(fs.charges), 0.05
        ths = [threading.Thread(target=lambda s=s: got.append(P(s)["state"])) for s in ids]
        [x.start() for x in ths]
        [x.join() for x in ths]
        fs.pause = 0
        who = [u for u in disk()["upgrades"].values() if u["email"].startswith(f"rush{many}x")]
        check(f"computers, {many} press at once for the last one: one is charged and promised it, nobody else is charged", sorted(got) == ["changed"] * (many - 1) + ["paid"] and len(fs.charges) == n + 1 and [u["computer"] for u in who] == [True] and count()["left"] == 0, got)

    # the last one, and the card fails
    stock(1)
    sid, h = at_platinum("lastno", card="declined")
    r = P(sid)
    page = fs.pages[r["url"].rsplit("/", 1)[1]]["ask"]
    other, h2 = at_platinum("lastother")
    check("computers, the last one and a declined card: it stays set aside while Stripe's page can be paid, and that page says what comes with it", r["state"] == "checkout" and count()["held"] == 1 and shows(h2) == GONE
          and "with a Mac mini included" in page["custom_text"]["submit"]["message"] and page["payment_method_types"] == ["card"] and page["subscription_data"]["metadata"]["computer"] == "yes"
          and 1800 <= page["expires_at"] - time.time() <= 1900 and list(disk()["upgrade_open"].values())[0]["until"] >= page["expires_at"], page)
    back = go(page["cancel_url"].split(".test", 1)[1] if ".test" in page["cancel_url"] else page["cancel_url"].split("/upgrade", 1)[0] and "/upgrade" + page["cancel_url"].split("/upgrade", 1)[1])[1]
    check("computers: back without paying, it is free at once, the old payment page is dead, and both buyers can have it", count() == {**count(), "held": 0, "left": 1} and fs.pay_page(r["url"]) is None and shows(back) == WITH and shows(go("/upgrade?session_id=" + other)[1]) == WITH)
    P(other)
    check("computers: the one who came back finds it gone, before paying", P(sid) == {"state": "changed", "computer": False} and paid("lastno") == [] and plat("lastother")[0]["computer"] is True)

    # the last one on Stripe's page: paid, and not paid
    stock(1)
    sid, h = at_platinum("pagepaid", card="confirm")
    url = P(sid)["url"]
    other, h2 = at_platinum("pagewait")
    n = len(fs.charges)
    check("computers, Stripe's page: pressed again, and from a page that was reloaded, it is the same one", P(sid).get("url") == url and shows(go("/upgrade?session_id=" + sid)[1]) == WITH and P(sid).get("url") == url)
    r = P(other, False)
    ahead[0] = 29 * 60
    fs.pay_page(url)
    ahead[0] = 45 * 60
    asked = ups.sweep() or count()
    check("computers, the last one paid on Stripe's page at the last minute, the tab closed and no message from Stripe: found, written down, still promised", [u["computer"] for u in plat("pagepaid")] == [True] and asked["held"] == 0 and asked["left"] == 0 and len(fs.charges) == n + 2, (plat("pagepaid"), asked))
    deliver()
    check("computers: Stripe's message afterwards changes nothing", len(plat("pagepaid")) == 1 and count()["left"] == 0)
    check("computers: who bought while the last one was set aside has none, and the owner can see that", r == {"state": "paid"} and plat("pagewait")[0]["computer"] is False and plat("pagewait")[0]["missed"] is True)
    ahead[0] = 0
    stock(1)
    sid, h = at_platinum("pageout", card="none")
    url = P(sid)["url"]
    ahead[0] = 32 * 60
    fs.down = True
    ups.sweep()
    kept = count() if False else {"held": len([1 for x in disk()["upgrade_open"].values() if x["computer"]])}
    fs.down = False
    ahead[0] = 34 * 60
    ups.sweep()
    check("computers, the last one and a payment page nobody paid: kept while Stripe can't be asked, free once it says so, and that page can't be paid any more", kept["held"] == 1 and count()["held"] == 0 and count()["left"] == 1 and fs.pay_page(url) is None and plat("pageout") == [])
    ahead[0] = 0
    sid, h = at_platinum("pageword", card="none")
    url = P(sid)["url"]
    fs.time_out(url)
    hook(ev("checkout.session.expired", {"object": "checkout.session", "id": url.rsplit("/", 1)[1], "status": "expired"}))
    check("computers: Stripe's own word that the page expired frees it too", count()["held"] == 0 and count()["left"] == 1)
    sid, h = at_platinum("pageno", card="none")
    P(sid)
    no(sid, "platinum")
    check("computers: a no after looking at the payment page frees it", count()["left"] == 1 and sees("/upgrade?session_id=" + sid) == "welcome" and whole("pageno", sid))

    # no answer, a key without the right, a restart in the middle
    sid, h = at_platinum("lostlast")
    real, fs.post = fs.post, None
    papp.billing.post = lambda path, p, key=None: (real(path, p, key), (0, {}))[1]   # Stripe does it, and every answer is lost
    n, r = len(fs.charges), P(sid)
    held = count()["held"]
    papp.billing.post = fs.post = real
    fresh = upsells.Upsells(papp.billing, clock=ups.clock, here=ucopy)               # the server starts again: nothing but the disk
    ahead[0] = 11 * 60
    fresh.sweep()
    check("computers, charged but the answer lost, and the server restarts: one charge, found in Stripe, written down and promised", r["state"] == "error" and "can't be charged twice" in r["message"] and held == 1 and len(fs.charges) == n + 1
          and [u["computer"] for u in plat("lostlast")] == [True] and count()["left"] == 0 and count()["held"] == 0, (r, plat("lostlast"), count()))
    ahead[0] = 0
    stock(1)
    sid, h = at_platinum("downlast")
    papp.billing.post = lambda *a: (0, {})
    r = P(sid)
    papp.billing.post = real
    check("computers, Stripe never heard it: still set aside, and the second press pays once", r["state"] == "error" and count()["held"] == 1 and P(sid) == {"state": "paid"} and paid("downlast") == [899700] and plat("downlast")[0]["computer"] is True)
    stock(1)
    sid, h = at_platinum("denied")
    fs.deny = True
    r = P(sid)
    fs.deny = False
    check("computers: a key that may not charge frees it at once", "nothing was charged" in r["message"] and count()["held"] == 0 and count()["left"] == 1)
    d = disk()
    gone = next(k for k, u in d["upgrades"].items() if u["email"] == "downlast@example.com" and u["offer"] == "platinum")
    d["upgrades"].pop(gone)
    (pdata / "billing.json").write_text(json.dumps(d))
    n = len(fs.charges)
    check("upgrade: a record that got lost is not a second charge: Stripe is asked first, and it is written down again", P("cs_test_u" + "downlast".ljust(12, "x")) == {"state": "paid"} and len(fs.charges) == n and plat("downlast")[0]["computer"] is True)

    # refunds, the owner's button, the number
    stock(0)
    s = sub("downlast")
    hook(ev("charge.refunded", {"object": "charge", "id": "ch_plat", "customer": "cus_downlast", "amount": 899700, "amount_refunded": 899700, "refunded": True, "description": "Subscription creation", "billing_details": {"email": "downlast@example.com"}}))
    hook(ev("customer.subscription.deleted", {**s, "status": "canceled"}))
    check("computers: a refund and a cancel give nothing back", count()["left"] == 0 and plat("downlast")[0]["ended"] and plat("downlast")[0]["computer"] is True)
    rows = json.loads(urllib.request.urlopen(urllib.request.Request(bp + "/admin/billing", headers={"Authorization": "Bearer " + akey})).read())["upgrades"]
    key = next(u["key"] for u in rows if u["email"] == "downlast@example.com" and u["computer"] is True)
    check("computers: only the owner's key frees one, once", post(bp + "/admin/billing", {"action": "computer", "key": key, "on": False}, "nope")[0] == 401 and admin({"action": "computer", "key": key, "on": False})[0] == 200
          and count()["left"] == 1 and admin({"action": "computer", "key": key, "on": False})[0] == 400 and count()["left"] == 1)
    key = next(u["key"] for u in rows if u["email"] == "pagewait@example.com" and u["computer"] is False)
    check("computers: the owner can give one to an order that missed it", admin({"action": "computer", "key": key, "on": True})[0] == 200 and count()["left"] == 0 and plat("pagewait")[0]["computer"] is True)
    now = int(os.environ["UPGRADE_COMPUTERS"])
    os.environ["UPGRADE_COMPUTERS"] = str(now + 2)
    up = count()["left"]
    os.environ["UPGRADE_COMPUTERS"] = str(now - 1)
    down = count()["left"]
    os.environ["UPGRADE_COMPUTERS"] = str(now)
    check("computers: the number can be raised and lowered with a setting, and never goes below none", (up, down) == (2, 0))
    os.environ["UPGRADE_COMPUTERS"] = str(now + 1)
    fresh = upsells.Upsells(papp.billing, clock=ups.clock, here=ucopy)
    check("computers: the count is the same after a restart", fresh.view()[1]["computers"] == count() and count()["left"] == 1 and count()["promised"] == now)

    # a second payment for the same thing can't pass unseen
    sid = "cs_test_u" + "comp2".ljust(12, "x")
    two = fs._start("cus_comp2", "price_testplatwithout", sub("comp2")["metadata"])
    deliver()
    rev = [x for x in json.loads((pdata / "billing.json").read_text())["review"] if x["type"] == "upgrade paid twice"]
    check("upgrade: if Stripe ever reports a second yearly payment for one offer, it is put under Needs a look", len(rev) == 1 and two["id"] in rev[0]["note"] and len(plat("comp2")) == 1, rev)

    # the price changes under an open attempt (a Build Room yes in another tab)
    stock(1)
    sid, land = first("twotabs", card="confirm")
    sees(land)
    d = disk()
    d["upgrade_seen"][billing.session_hash(sid)]["platinum"] = {"at": time.time()}
    (pdata / "billing.json").write_text(json.dumps(d))
    u1 = P(sid)["url"]
    fs.pay_page(press(sid)["url"])
    deliver()
    r = P(sid, True, 699700)
    check("computers, two tabs: the payment page at the other price is called off before the right one opens", r["state"] == "checkout" and r["url"] != u1 and fs.pay_page(u1) is None and fs.pay_page(r["url"]) and (deliver() or paid("twotabs") == [199700, 699700]), (r, paid("twotabs")))

    # one person, two first orders, both payment pages wanted
    stock(2)
    s1, _ = at_platinum("twice", card="confirm")
    u1 = P(s1)["url"]
    s2 = fs.first_order("cs_test_u" + "twiceagain".ljust(12, "x"), "twice", card="confirm")
    sees("/welcome?session_id=" + s2)
    no(s2)
    sees("/upgrade?session_id=" + s2)
    r = P(s2)
    check("upgrade: one person with two first orders can't pay twice for the same offer", r["state"] == "checkout" and r["url"] != u1 and fs.pay_page(u1) is None and fs.pay_page(r["url"]) and (deliver() or P(s1) == {"state": "paid"}) and paid("twice") == [899700] and count()["left"] == 1, (r, paid("twice"), count()))
    fs.prices["price_testroom1"]["recurring"]["trial_period_days"] = 7
    ups.prices.clear()
    why = ups.view()[0]["why"]
    del fs.prices["price_testroom1"]["recurring"]["trial_period_days"]
    ups.prices.clear()
    check("upgrade: a Stripe price with free days on it keeps the offer off", "free days" in why)

    # the videos
    (pdata / "media").mkdir(exist_ok=True)
    look = lambda plan, c: go(f"/upgrade/look/a-long-word-only-the-owner-has?offer=platinum&plan={plan}&computer={c}")[1]  # noqa: E731
    os.environ["UPGRADE_LOOK"] = "a-long-word-only-the-owner-has"
    film = lambda plan, c: (re.findall(r'id="film"[^>]* poster="/media/([\w-]+)\.jpg" src="/media/([\w-]+)\.mp4"', look(plan, c)) or [None])[0]  # noqa: E731
    put = lambda *n: [(pdata / "media" / x).write_bytes(b"x") for x in n]  # noqa: E731
    put("platinum.jpg", "platinum-computer-after-yes.mp4", "platinum-computer-after-no.mp4")
    only = [film(p, c) for p in ("with", "without") for c in ("yes", "no")]
    put("platinum-after-yes.mp4", "platinum-after-no.mp4", "platinum-after-no.jpg")
    every = [film(p, c) for p in ("with", "without") for c in ("yes", "no")]
    (pdata / "media" / "platinum-computer-after-yes.mp4").unlink()
    check("computers, the videos: each buyer gets the cut that is true for them, and the computer cut never plays once none is left", only == [("platinum", "platinum-computer-after-yes"), None, ("platinum", "platinum-computer-after-no"), None]
          and every == [("platinum", "platinum-computer-after-yes"), ("platinum", "platinum-after-yes"), ("platinum", "platinum-computer-after-no"), ("platinum-after-no", "platinum-after-no")] and film("with", "yes") == ("platinum", "platinum-after-yes"), (only, every))
    stock(0)
    sid, h = at_platinum("filmgone")
    os.environ["UPGRADE_BUILD_ROOM"] = "off"
    sid, land = first("nofirst")
    alone = go(land)[1]
    os.environ["UPGRADE_BUILD_ROOM"] = "on"
    check("computers, the videos: with the Build Room page off, the cut that says they just said no to it doesn't play", "OFFER='platinum'" in alone and 'id="film"' not in alone and "CENTS:899700" in alone)
    check("computers, the videos: a real page after the last one has the plain cut, and its address is never kept by a browser with the page", "computer-after" not in h and "/media/platinum-after-no.mp4" in h)
    for f in (pdata / "media").glob("platinum*"):
        f.unlink()
