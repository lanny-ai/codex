# AI Momentum Studio: how it is built from Build Room OS

AI Momentum Studio is Build Room OS sold as a self-serve subscription. It has no Build Room branding and none of the live program. It is not a copy of the code. There is one source (everything under `buildroom/`), one brand file (`brand/studio.json`) and one build step (`build-brand.py`). Run the build and you get a complete Studio product in its own folder. Change a Build Room tool and the next Studio build has the change.

Nothing in the Build Room source was altered to make this work. Build Room builds exactly as before.

## How to run it

```
python3 buildroom/build-brand.py --check          # builds buildroom/dist/studio and fails if anything leaked
python3 buildroom/tests/studio/run_tests.py       # the full proof, about six minutes
python3 buildroom/tests/studio/run_tests.py --quick
```

`buildroom/dist/` is not kept in git. The Studio output is always made fresh, never edited by hand.

## What the build step does

1. **Takes the files that make the product.** The 43 tools, the shared files, the blank customer file, the connector, the tests, the zip builder and the few documents the tests read. The list is `include` in the brand file.
2. **Applies the audited edits.** About 50 exact pieces of Build Room text that Studio drops or rewords (the live-program audit, below). Each one names its file, the exact text, the new text and the reason. If Build Room later changes one of those sentences, the Studio build stops and shows which edit to look at. A wording change cannot slip through unreviewed.
3. **Protects the names that must not change** (`keep`, below).
4. **Applies the rules** to every file and every file name, in order: the product name, the customer's file, the tool names, member to builder, the domain.
5. **Checks for leaks** (`forbidden`): the Build Room name in any spelling, its web address, "member", "Business File", the room code, the host, the community, live sessions, the monthly calendar, the Build Room logo.

Every file gets the same rules, so a test and the script it tests still agree, and a page still matches the server behind it. That is why all 18 Build Room test suites pass on the Studio output without a single Studio-only test.

## The names

| Build Room | Studio |
|---|---|
| Build Room OS, Build Room | AI Momentum Studio |
| member | builder |
| Business File, `BUILDROOM_BUSINESS_FILE.md` | Studio File, `STUDIO_FILE.md` |
| tools named `buildroom-brand-kit` | `studio-brand-kit` |
| connector tools named `buildroom_status` | `studio_status` |
| `buildroom_start_session`, `buildroom_list_sessions` | `studio_start_build`, `studio_list_builds` |
| Session Log (section 8 of the file) | Build Log |
| membership (of the product) | subscription |
| room code | access code |
| guide.aimomentumlabs.com | studio.aimomentumlabs.com |
| the keys folder `~/.buildroom` | `~/.aimomentum-studio` |

## What is NOT renamed, and why

- **The `br_` prefix on GoHighLevel custom values** (`br_optin_headline` and 117 more) and the email template names `BR 01` to `BR 14`. One shared snapshot creates them and both products load it. Rename the prefix and Studio would look for values the snapshot does not hold.
- **The `br_` at the start of every personal access key.** It is an opaque token, not wording, and it shares the prefix rule above.
- **The server's own setting names** (`BUILDROOM_DATA_DIR`, `BUILDROOM_JOIN_CODE` and eight more). Only the owner ever sees them. Studio runs as its own service with its own settings, so they cannot clash, and one set of operator instructions covers both products.
- **Members who are not the customer:** a team member, an audience member, a community member in the customer's own community, a founding-member launch, a member of the cohort.
- **The customer's own events.** The Webinar Builder, Event Launcher and Speaking Engine talk about live sessions, hosts, cohorts, communities and run sheets because the customer runs those events. All of it stays.
- **Made-up businesses in tests and examples.** They carry no Build Room name, so no rule touches them.
- **Internal file names** such as `business-file-protocol.md`. Claude loads them by name. They are not wording a customer reads.

## The live-program audit: what Studio drops or rewords

Read file by file, not found and replaced. The full list with reasons is `edits` and `rules` in the brand file.

**Sign-up and access.** Build Room gives out a room code at a live session and the host approves requests. In Studio the join page asks for an access code and the messages name no host. This keeps the connector testable now. Stripe replaces it later.

**The host.** "Your host can see your numbers", "send it to your host", "check with the host" become the AI Momentum Studio team. The host dashboard becomes the owner dashboard. Its list of people to check in on stays, because a subscription business needs it too. "Who needs a nudge" becomes "who has gone quiet", and the suggested note no longer offers a quick call.

**The program itself.** The navigator and its map described "a monthly-theme, weekly-session program" and "guided weekly builds". Studio says a set of guided builds, run whenever the builder chooses. The table of live sessions kept as notes is dropped. "Themes on the 2026 roadmap (sessions arriving through the year)" becomes "Themes with no tool yet", and Studio promises nothing about what arrives when.

**The monthly calendar.** About a dozen tools were first taught as weeks of a month. Their notes said things like "from Week 1", "Week 2 builds on this", "this closes the Operations month", "May's theme drops next week". Build Room no longer runs on program weeks either, so since 2026-12-19 the Build Room source itself names the session it meant ("the Signature Offer session") and the edits that did this for Studio are gone. The rules still turn any old header such as "BUILD ROOM · AI MOMENTUM LABS · APR WEEK 1" into a Studio one, and the leak check still catches a numbered week.

**The community and live sessions.** "Post your offer page in the Build Room community", "Bring your Deliverables Stack to Wednesday's session, we refine live" and "Need help? Ask in the Build Room" are dropped or point to the AI Momentum Studio team. Jenn keeps her credit for the Continuity System, without the words "community member".

**Things a Studio builder cannot reach.** The plugin zip on the members' Drive, the printed Say These Words guide (a PDF with the Build Room logo inside it), the Build Room logo image on four tool pages, the setup video line naming a Build Room member.

**Where a method came from.** Ten reference notes are reconstructions of the founder's recorded teaching, with dated quotes. Studio keeps them as cited history. The words "Build Room session", "host", "office hours" are taken out, and people quoted in them are "participants", never "builders".

**False alarms left alone.** Every mention of a live session, host, cohort, community, facilitator or run-of-show in the Webinar Builder, Event Launcher, Speaking Engine, LinkedIn Engine and Brainstorm tools. A numbered week in the Lead Gen Machine, the Funnel Map plan, a new hire's first month and a client's first weeks. The owner's "host" meaning the server.

## What the code showed that the plan did not expect

1. **"Session" cannot be swapped for "build" everywhere.** The word appears about 1,200 times in the tools and has four meanings: one run of a tool, the customer's own live session (a webinar, a discovery call), a chat in Claude or Codex, and field names inside scripts (`"sessions"` in an event file). A blind swap would break the event tools and tell a builder to "record the live build". So: on the public pages and in every connector message, "session" becomes "build" throughout. In the tools, the safe phrases change (the tool names, "next session", "Build Room session", "Session Log"). And the connector tells Claude to say "build" when it speaks to the customer. The rest of the tools' instructions still say "session" to Claude. Finishing that is a wording pass in the Build Room source, tool by tool, and both products would get it.
2. **Tests read more than the tools.** They also read the zip builder, the release notes and four documents. Those are in the Studio output so the tests can pass. Studio as sold is the connector and the 43 tools.
3. **The Build Room logo has the name drawn into the picture.** A text check cannot see it. Four tool pages carried it. Studio shows its name as plain text there until it has a logo. The small mark on the public pages has no lettering and is unchanged.
4. **Two tool names read oddly:** `studio-ad-studio` and `studio-website-design-studio`. Customers mostly see the plain names (Ad Studio, Website Design Studio). A different prefix is one line in the brand file.

## Not decided, and not invented

- Prices are the owner's and are written only on the plans page (`plans.html`). The brand file names none.
- Colors. The brand file has a place for them (`colors.replace`). It is empty, so Studio uses today's palette.
- A logo and a support address. The output says "the AI Momentum Studio team" and gives no email address.

## What the next pieces will need

**The Studio service on Railway (live since 2026-12-05)**
- Service `studio-connector`, in the same Railway project as the Build Room connector, with its own data volume at `/data` and its own settings (same names as Build Room).
- It deploys from the branch `studio-release`, which holds the built Studio tree and nothing else. To release: `bash buildroom/brand/publish-studio.sh`. It builds, runs the leak check, and pushes. Once this is on `main`, `.github/workflows/studio-release.yml` does that on every merge that touches Build Room: it builds Studio, runs the checks, and publishes only if they pass. A failed run publishes nothing, so Studio stays on its last good version; the run shows on GitHub under Actions. The full suite (every Build Room suite on the Studio output) is still run by hand before larger changes.
- Sign-up is closed (no access code is set). The owner page at `/admin` issues links by hand.
- Still to do: point studio.aimomentumlabs.com at the service, and set the owner's own admin key on it.
- Pooling results with Build Room. Each service keeps its own usage log, and the two logs name things differently (`studio_report` and `buildroom_report`, `builder` and `member`). The benchmark needs one reader that takes both logs. The list of results that can be shared is identical in both, and a test checks that it stays so.

**Payment to access (built 2026-12-05, Studio only, in `brand/studio-overlay/`)**
- Stripe tells the Studio service about every payment at `/webhooks/stripe`. A first payment for a Studio offer creates the builder's access. A renewal moves the paid-through date. A cancellation stops access at once. A missed payment stops it seven days after the paid-through date.
- The buyer gets their link by email, sent by the Studio service through GoHighLevel (`GHL_TOKEN` and `GHL_LOCATION_ID` on the service), and on the page they land on after paying (`/welcome`). Either one is enough. The owner page can email a fresh link to anyone with one button.
- Settings on the Studio service: `BUILDROOM_BILLING_MODE=enforce`, `BUILDROOM_BILLING_PROVISION=on`, `BUILDROOM_STRIPE_PRODUCTS` (the monthly product), `BUILDROOM_CHECKOUT_SKUS` (`studio_month:31,studio_year:365`), `STRIPE_WEBHOOK_SECRET`, and optionally `BUILDROOM_WELCOME_HOOK_URL`.
- A new offer with a new product or a new `offer_sku` must be added to those two settings, or its payments are ignored.
- A refund of the one-time yearly payment is not automatic. It shows on the owner page under Payments, Needs a look.
- None of this is in Build Room. The payments module and its changes to the connector, the sign-up pages, the image and the connector tests live in `brand/studio-overlay/`, and only the Studio build applies them. Build Room access is still given by hand.
- If Build Room's connector changes where the overlay touches it, the Studio build stops and says where. Redo that change against the new file and save `payments.patch` again.

**The plans page (built 2026-12-10, Studio only, in `brand/studio-overlay/`)**
- `plans.html` is the public sales page: what Studio is, a sample of the tools, the finished example, what it will and will not do, the offers, and questions. Prices on it are the owner's, set 2026-12-31 for the January live event: $127 a month and $997 a year, each renewing until canceled. The page's trial wording ($1 for 30 days, then $47 a month) stays in the file and shows only if the trial link is set again; it is not set now. Builders who joined at an earlier price keep it.
- It has three checkout links, set on the Studio service: `BUILDROOM_PLAN_TRIAL_URL` (the $1 trial), `BUILDROOM_PLAN_MONTH_URL` and `BUILDROOM_PLAN_YEAR_URL` (Stripe payment links, https). It shows at the site root and at `/plans` when the trial link is set, or when both plan links are set, and it shows only the offers whose link is set. With the trial link set, every main button goes to the trial and the page explains it: $1 today, $47 a month after 30 days until canceled, no $47 if canceled before then. Without it, the page is the two-plan page that says there is no free trial. Until a link is set the root is still the guide, so there is never a page with a dead button. The guide is always at `/guide`.
- **Launch blocker (2026-12-16): buyer delivery is not proven end to end.** The page makes no promise about how or when the personal link arrives. Before launch, one real purchase must show the link reaching the buyer. In the code the link shows on `/welcome` only if Stripe's event for that checkout has already reached the service, and the email copy needs `GHL_TOKEN` and `GHL_LOCATION_ID`, which the Studio service does not have yet. Once delivery is proven, put the confirmed wording back on the page and in its test.
- The pre-launch sale: `BUILDROOM_PROMO_ENDS` is its real end, an ISO date and time with its UTC offset (`2027-01-15T23:59:00-07:00`). The sale block and countdown show only with the trial link and only before that moment; the countdown runs to that one fixed time and cannot reset. `preview` shows the block with a labeled placeholder, for review only. Planned prices ($97 a month, $997 a year) are written as planned, with no checkout link. The first sale (decided 2026-12-16) runs seven days and ends December 23, 2026 at 11:59 PM Pacific Standard Time: `BUILDROOM_PROMO_ENDS=2026-12-23T23:59:00-08:00`.
- In the page, `<!--trial-->...<!--/trial-->` shows only when that link is set and `<!--notrial-->...<!--/notrial-->` only when it is not; `month`, `year`, `manage` and `support` work the same way.
- Each payment link needs `offer_sku` in its metadata (`studio_trial`, `studio_month` or `studio_year`) and must send the buyer to `/welcome?session_id={CHECKOUT_SESSION_ID}` after paying. The product behind the two prices must be listed in `BUILDROOM_STRIPE_PRODUCTS`, or renewals and cancellations are ignored.
- `BUILDROOM_BILLING_URL`, when set, is the link the page gives for canceling or changing a card (Stripe's customer portal). Without it the page says to contact the team.
- The tool count on the page is the live one. Every tool the page names is checked against the guide by a test, so a renamed tool stops the release instead of leaving a wrong name on the page.
- To change a price, change it in Stripe and in `plans.html` together. Nothing reads the price from Stripe.
- The page has three pictures (`plans-hero.jpg`, `plans-file.jpg`, `plans-desk.jpg` in the overlay), served at `/plans/art/`. They are AI-generated illustrations with no people, no words and no product screenshots; the prompts are in `brand/studio-art/README.md`. A picture in the overlay is copied as it is, because no rule can reword a picture: look at any new one before adding it.

**One business per subscription (built 2026-12-16, Studio only, in `brand/studio-overlay/`)**
- This is the difference between the two products. Build Room works on any number of Business Files. A Studio subscription works on one Studio File, for one business.
- How: the Studio service makes a random File ID the first time a builder starts (the `studio_file_id` tool), Claude writes it into the heading of the Studio File, and every build start must carry it. A start with no ID, or with another file's ID, is refused with a plain message. Nothing from inside the file is sent, only the ID. After seven days only a fingerprint of the ID is kept on the service.
- Every build's instructions also end with a note that the subscription covers the builder's own business, so tools that can work on a client or a prospect (Discovery Engine, Local Presence Audit and others) stay on the builder's own.
- Starting a different business, or a lost file, goes through support: the builder writes in, and the owner page (Payments) has **Allow a new file** for that builder. The old file then stops working with Studio and a new ID is made on their next start.
- Settings on the Studio service: `BUILDROOM_ONE_FILE=on` switches it on (off by default, and Build Room has none of this code). `BUILDROOM_SUPPORT_EMAIL` is the address the refusals and the plans page give; without it they say "contact the AI Momentum Studio team".
- What it is not: a lock. The Studio File is the builder's own text file, so someone determined can copy the ID line into a second file. It stops ordinary use on several businesses, and the subscription terms cover the rest.
- The guide still lists phrases such as "research this client before I talk to them". In Studio those builds now stay on the builder's own business; the guide wording has not been changed yet.

**The welcome page (after paying)**
- It shows a welcome video once one is uploaded to the Studio service as `welcome.mp4` (and `welcome.jpg` for its still frame), with the admin key: `curl -X PUT --data-binary @welcome.mp4 -H "Authorization: Bearer <admin key>" <Studio address>/admin/media/welcome.mp4`. Until then the page shows no video block. The script is in `brand/studio-art/welcome-video-script.md`.
- Under the Claude steps, a **Copy instructions for Skydive** button copies step-by-step instructions, with the buyer's link in them, for ChatGPT Skydive on a Mac to do the setup while they watch. It has not been tried with Skydive yet. The page tells the buyer that ChatGPT will see their link.
- No ChatGPT setup steps yet: using the tools from ChatGPT itself has not been tested, and the tools expect to read and write the Studio File on the builder's computer.

**Studio's own guide and onboarding email**
- The Quick Start Guide and Start Here pages build for Studio today, but they are Build Room's pages with the names changed. They still list a join page with an access code.
- A setup video. The page shows a video only when one is uploaded to the Studio service.
- A printed Say These Words guide, if Studio wants one.
- The welcome email the owner page writes says "Your AI Momentum Studio link". With Stripe it should come from the purchase.
- A way for builders to get the four tool pages (Brainstorm Board, Business File Viewer, Rent Calculator, Quick Start) and the Pages zip the offer-page tools mention. In Build Room these came in the download.

## Build notes

**2026-12-14, the YouTube Engine (the 50th tool).** It ships in Studio with no change to the brand file: `include` takes all of `skills/` and `tests/`, so the tool and its suite `youtube` are picked up by the build. No `edits` entry and no overlay change were needed, and `payments.patch` still applies. The connector's release notes tool now returns the newest rows down to the newest download (three rows today), which the overlay does not touch. The three failures the Studio test run shows on main are unchanged, and none come from this tool: the leak check on four Social Engine lines, its paired check, and the Social suite on the Studio output. Two things in the tool are said plainly to builders as not confirmed: the scorecard's export reader is tolerant and its header names were never checked against a real YouTube Studio export, and the GoHighLevel drafts are beta and ran only against a stand-in, never a real account.

**2026-12-19, program weeks removed from the Build Room source.** The Copy Engine, Signature Offer and Positioning & Messaging were reworked, and every prompt and knowledge file that still said "Week 2", "April, Week 2", "Wednesday's session" or "loaded into Claude Cowork?" now names the session instead. The 75 edits whose Build Room text no longer exists were removed, because the source now says what they said for Studio. The signature-offer knowledge base no longer needs its exception to the numbered-week leak pattern, so that exception is gone too. `payments.patch` is unchanged.

**2026-12-19, session reporting and lighter endings.** The navigator's program map no longer says which month and weeks the Source Watcher and Second Brain were taught in, so the two edits that removed that wording for Studio are gone. The connector now hands out a run id, takes four end states and leaves test accounts out of the owner's numbers; none of it needs an edit. `payments.patch` was rebuilt by a three-way merge onto the new `server.py`, `join.py` and connector tests: its changes are the same, only their line positions moved.

**2026-12-22, Cash Check, Margin Check and the local path (51st and 52nd tools).** Both ship in Studio with no change to the brand file: `include` takes all of `skills/`, `shared/` and `tests/`, so the two tools, their shared reader (`shared/money/money_files.py`) and the suites `cashcheck` and `margincheck` are picked up by the build. No `edits` entry was needed, and `payments.patch` still applies as it is. Their workbook fixtures are made fresh by each test run, because the build takes text files only.

**2026-12-23, Customer Care (53rd tool).** Ships in Studio with no change to the brand file. Its suite is `customercare`, with two parts of its own for the pages and the GoHighLevel script.

## Adding to it later

- **A new Build Room tool** needs nothing. It is picked up by the next build.
- **New Build Room wording about the live program** is caught by the leak check if it uses a known phrase. Add an edit or a rule to the brand file, never to the output.
- **A real phrase the leak check mistakes for the live program** (a made-up business's own "Wednesday", a count of posts per week) gets an `except` on that pattern, with the reason. A leak stops the automatic release, so Studio stays on its last version until it is fixed: this happened on 2026-12-10 when the Social Engine was added.
- **A new name that must not change** goes in `keep`, with the reason.
- **Another brand** is another file beside `studio.json`.

## The offers after the first order

Right after someone pays for the Studio on one of the two live payment links, they can be shown up to two offers, once, before their welcome page. They are set up in `studio-overlay/buildroom/connector/upgrade.json`, each page's words are in its own file beside it (`upgrade-first.md`, `upgrade-platinum.md`), and `upsells.py` says how each is switched on. An offer with a missing price, missing words or a Stripe price that doesn't match stays off, and the buyer goes straight to the welcome page. Platinum comes with a computer while there are any left. `upsells.py` counts them ("The computers" at its top), and the setting `UPGRADE_COMPUTERS` changes how many there were. The pages' checks are in `studio-overlay/buildroom/tests/connector/upsell_tests.py`.
