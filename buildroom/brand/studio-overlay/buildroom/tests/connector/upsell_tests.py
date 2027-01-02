"""The checks for the offers a buyer sees once after the first order (upsells.py). run_tests.py calls run() with its own helpers.
Made-up buyers, and a stand-in for Stripe (fake_stripe.py). Nothing here talks to anyone."""


def run(helpers, session):
    globals().update({k: v for k, v in helpers.items() if not k.startswith("__")})  # the brand build renames some of its helpers, so the order maker comes by hand
    # ---- the offers after the first order (upsells.py), with a stand-in for Stripe ------------
    import upsells
    from fake_stripe import FakeStripe
    check("upgrade: the form encoding Stripe needs", billing.stripe_form({"a": 1, "m": {"k": "v"}, "l": [{"p": {"q": 2}}], "t": True, "n": None})
          == [("a", "1"), ("m[k]", "v"), ("l[0][p][q]", "2"), ("t", "true")])
    ukeys = ("UPGRADE_BUILD_ROOM", "UPGRADE_PLATINUM", "UPGRADE_PRICE_BUILD_ROOM", "UPGRADE_PRICE_PLATINUM_WITH", "UPGRADE_PRICE_PLATINUM_WITHOUT", "UPGRADE_HOOK_URL", "UPGRADE_LOOK", "UPGRADE_MEDIA",
             "STRIPE_API_KEY", "BUILDROOM_BILLING_MODE", "BUILDROOM_BILLING_PROVISION", "BUILDROOM_CHECKOUT_SKUS", "BUILDROOM_STRIPE_PRODUCTS", "BUILDROOM_EVENT_FILE_URL", "BONUS_SKUS", "BONUS_PRICES",
             "COMMUNITY_URL", "COMMUNITY_IN_HOOK", "COMMUNITY_OUT_HOOK", "COMMUNITY_TEST")
    ukeep, ureal = {k: os.environ.get(k) for k in ukeys}, (papp.billing.fetch, papp.billing.post, papp.billing.send, papp.door.send, papp.upsells.here)
    try:
        for k in ukeys:
            os.environ.pop(k, None)
        os.environ.update(BUILDROOM_BILLING_MODE="enforce", BUILDROOM_BILLING_PROVISION="on", BUILDROOM_CHECKOUT_SKUS="studio_month:31,studio_year:365", BUILDROOM_STRIPE_PRODUCTS="prod_BR,prod_BR2",
                          BUILDROOM_EVENT_FILE_URL="https://event.example.test/my-file", BONUS_SKUS="all", BONUS_PRICES="12700,99700", COMMUNITY_URL="https://club.example.test/in",
                          COMMUNITY_IN_HOOK="https://crm.example.test/in", COMMUNITY_OUT_HOOK="https://crm.example.test/out")
        fs = FakeStripe({"price_testroom1": (199700, "prod_room"), "price_testplatwith": (300000, "prod_plat"), "price_testplatwithout": (400000, "prod_plat"), "price_testfirst": (199700, "prod_BR")})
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
        ups = papp.upsells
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
            return "room" if "OFFER='build_room'" in h else ("platinum with" if "CENTS=300000" in h else "platinum without") if "OFFER='platinum'" in h else "done" if "All of it is yours" in h else at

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

        def press(sid, offer="build_room", cents=199700):
            return post(bp + "/upgrade/buy", {"session_id": sid, "offer": offer, "cents": cents})[1]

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
        check("upgrade: the owner's payments page lists it, and says which offers are on", bv["upgrades"][0]["email"] == "yearly@example.com" and [o["on"] for o in bv["offers"]] == [True, False] and "no price is set" in bv["offers"][1]["why"], bv["offers"])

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
        sid, land = first("half")
        check("platinum, switched on with no prices or words yet: skipped, and no page mentions it", sees(land) == "room" and "latinum" not in go(land)[1] and no(sid) == 200 and sees(land) == "welcome" and "words still missing" in ups.view()[1]["why"])
        ujson["offers"][1]["plans"]["with"]["cents"], ujson["offers"][1]["plans"]["without"]["cents"] = 300000, 400000
        (ucopy / "upgrade.json").write_text(json.dumps(ujson))
        w = (ucopy / "upgrade-platinum.md").read_text()
        w = w.replace("## what you get\nTODO", "## what you get\n- A call | With <b>owners</b>.\n- [with] The Build Room, too | You keep it.\n- [without] The Build Room, included | It comes with it.").replace("## questions\nTODO", "## questions\n- Is it for me? | Maybe.").replace("## order list\nTODO", "## order list\n- A call | Weekly.")
        (ucopy / "upgrade-platinum.md").write_text(w.replace("TODO", "Words for {PRICE}"))
        check("platinum: with its prices and words in, it is on", [o["on"] for o in ups.view()] == [True, True], ups.view())

        def walk(who, a, b, **kw):
            """Answer both pages. Returns what the buyer saw."""
            sid, land = first(who, **kw)
            saw = [sees(land)]
            for offer, yes in (("build_room", a), ("platinum", b)):
                cents = 199700 if offer == "build_room" else 300000 if "with" == saw[-1].split()[-1] else 400000
                press(sid, offer, cents) if yes else no(sid, offer)
                saw.append(sees("/upgrade?session_id=" + sid))
            deliver()
            return saw, [c[1] for c in fs.charges if c[0] == "cus_" + who], whole(who, sid) and (sees(land) in ("welcome", "done"))
        for who, a, b, saw, paid in (("yy", 1, 1, ["room", "platinum with", "done"], [199700, 300000]), ("yn", 1, 0, ["room", "platinum with", "done"], [199700]),
                                     ("ny", 0, 1, ["room", "platinum without", "done"], [400000]), ("nn", 0, 0, ["room", "platinum without", "welcome"], [])):
            got = walk(who, a, b)
            check(f"both offers, {'yes' if a else 'no'} then {'yes' if b else 'no'}: the right pages, the right charges, and everything they paid for first", got == (saw, paid, True), got)
        sid, land = first("words")
        h = go(land)[1]
        press(sid)
        h2 = go(land)[1]
        check("both offers: the first page now says one more is coming, and Platinum knows they took the Build Room", "You see one more page, then your welcome page." in h and "The Build Room is yours." in h2 and "The Build Room, too" in h2 and "Build Room, included" not in h2)
        check("platinum page: its words can't break the page", "With &lt;b&gt;owners&lt;/b&gt;." in h2 and "Words for $3,000" in h2 and "TODO" not in h2 and "{PRICE}" not in h2)
        check("both offers: the finish lists only what they took", "Platinum: added" not in (no(sid, "platinum"), go(land)[1])[1] and "The Build Room: added" in go(land)[1])
        sid, land = first("platconfirm", card="confirm")
        no(sid) if sees(land) == "room" else None
        sees(land)
        back = fs.pay_page(press(sid, "platinum", 400000)["url"]).split(".test", 1)[1]
        check("platinum, the bank wants a confirmation: paid on Stripe's page and written down", sees(back) == "done" and [u["offer"] for u in ups_rec("platconfirm")] == ["platinum"] and whole("platconfirm", sid))
        check("platinum: a page opened before the Build Room was added can't charge the other price", (lambda s_: (sees(s_[1]), press(s_[0]), press(s_[0], "platinum", 400000)))(first("swap"))[2] == {"state": "changed"})
        os.environ["UPGRADE_BUILD_ROOM"] = "off"
        sid, land = first("platonly")
        check("platinum alone: it is the first page, at the price without the Build Room", sees(land) == "platinum without" and no(sid, "platinum") == 200 and sees(land) == "welcome" and whole("platonly", sid))
        os.environ["UPGRADE_BUILD_ROOM"] = "on"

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
        check("upgrade: the owner's copy opens with the right word only, shows each page, and can't charge", "LOOK=true" in look() and "CENTS=300000" in look("?offer=platinum&plan=with") and "All of it is yours" in look("?offer=done") and "SID=''" in look() and look(w="wrong-word-wrong-word-x") == "", [look()[:80], "LOOK=true" in look(), "CENTS=300000" in look("?offer=platinum&plan=with"), "All of it is yours" in look("?offer=done"), "SID=''" in look(), look(w="wrong-word-wrong-word-x")[:80]])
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
        check("upgrade, as shipped: the Build Room's words are complete, and Platinum waits for its prices and words", upsells.words(CON / "upgrade-first.md")[1] == [] and "no price is set" in ups.view()[1]["why"] if "TODO" in (CON / "upgrade-platinum.md").read_text() else True)
    finally:
        papp.billing.fetch, papp.billing.post, papp.billing.send, papp.door.send, papp.upsells.here = ureal
        for k, v in ukeep.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        papp.join.hits.clear()
