# Build Room connector (pilot)

A remote MCP server that serves Build Room OS to current members, so nobody downloads a zip each week. A member connects once; every session they start comes from this server, checked against the member list each time. Updates reach everyone the moment the skills change here.

**What stays on the member's computer:** their Business File and everything they make. No tool asks for the Business File or stores it. Scripts a session needs run on the member's machine.

## Pilot: a member list you control

For the pilot, membership is a short list in `members.json` (kept out of git). The check lives in one place in `server.py` (`AllowlistSource`), so GoHighLevel can replace it later without changing anything a member sees.

```
python3 members.py --base-url https://YOUR-HOST add someone@example.com --until 2026-12-31 --name "Pat"
python3 members.py list
python3 members.py lapse someone@example.com          # access stops on their next request
python3 members.py reactivate someone@example.com
python3 members.py new-key someone@example.com        # a lost or shared key; the old one stops at once
python3 members.py remove someone@example.com
```

`add` and `new-key` print the member's access key and their connection instructions **once**. Only a fingerprint (sha256) of the key is stored. Send the key to the member privately.

Rules the server applies on every request:

| Member | Result |
|---|---|
| Key not on the list | Refused at connection (a mistyped link fails when it is added) |
| `active`, no end date or end date not passed | Allowed |
| `active`, end date passed by 7 days or less | Allowed (grace period, set by `grace_days` in members.json) |
| `active`, end date passed by more than 7 days | Connects, every session refused: "Your Build Room access has expired" |
| `lapsed` | Connects, every session refused: "Your Build Room membership is not current" |

Each refusal tells the member their Business File and work stay on their computer.

## What a connected member gets

| Tool | Does |
|---|---|
| `buildroom_status` | Their access and the connector version |
| `buildroom_list_sessions` | All sessions with the words that start them |
| `buildroom_start_session` | One session's full instructions, plus its file list |
| `buildroom_get_file` | One reference or script file of a session (listed files only) |
| `buildroom_whats_new` | The latest release notes |

The member just talks as they do today ("Get found on Google"); Claude picks the session through these tools.

## Run it

```
python3 server.py --port 8787                     # http://127.0.0.1:8787/mcp
python3 server.py --host 0.0.0.0 --port $PORT     # on a host
```

Python 3.9 or later, nothing to install. Settings: `--members` / `BUILDROOM_MEMBERS` (path to members.json; keep it on a persistent disk), `--skills` / `BUILDROOM_SKILLS` (defaults to `../skills`), `BUILDROOM_USAGE_LOG` (one line per tool call: when, member email, tool, session, outcome; never a key or member content).

**Hosting:** it must be served over HTTPS. Any host that runs a Python web process works (Render, Railway, Fly.io, a small server behind a TLS proxy). Deploying is a push of this repository plus a members.json on the host's disk. `GET /health` answers for uptime checks.

## On Railway (live)

Project **buildroom-connector**, service **connector**, in the lanny-ai workspace. Address: `https://connector-production-caa1d67a.up.railway.app` (health: `/health`).

- It builds `buildroom/connector/Dockerfile` (set by `railway.json`) from `main`.
- It redeploys by itself when anything under `buildroom/connector/` or `buildroom/skills/` changes on `main`, so members get updated sessions within minutes of a merge. A merge that changes neither is skipped, which is expected.
- **The member list is the `BUILDROOM_MEMBERS_JSON` variable.** To change it: copy the variable's value from Railway into a local `members.json`, run `members.py` (add, lapse, reactivate, new-key, remove), then `python3 members.py export` and paste the line back as the variable's value. Railway redeploys in about a minute. Keep that local `members.json` somewhere private; it holds only key fingerprints.
- Usage lines (`usage {...}`) appear in the service's Deploy Logs.

## Sign-up for a live session: /join and /admin

`/join` is a page members open themselves. They enter their name, their Build Room email and the room code the host announces.

- **Pre-approved email** (on `BUILDROOM_PREAPPROVED`, a list of sha256 fingerprints of lowercase emails, built from the payment review): their personal link appears at once, with the setup steps.
- **Anyone else**: a request waits on `/admin`. Once approved, they come back to `/join`, enter the same email and get their link. "Approve and get link" gives you a link to send by hand.
- Someone already on the host's member list is told to use the link they were given. A member who signs up again is told their link still works and is asked before it is replaced; only "I lost it. Give me a new link" makes a new one and stops the old one. Someone whose access was stopped on `/admin` cannot get it back by signing up again.
- Sign-up closes after `BUILDROOM_JOIN_UNTIL` (UTC) or when `BUILDROOM_JOIN_CODE` is removed. Approvals and links keep working after it closes.
- `/admin` takes the admin key (only its sha256 is stored, in `BUILDROOM_ADMIN_KEY_SHA256`). It lists requests and sign-ups, and can approve, decline, or stop someone's access.
- Sign-ups and requests live in `signups.json` in `BUILDROOM_DATA_DIR`, a Railway volume mounted at `/data` (with `RAILWAY_RUN_UID=0` so the service can write to it). It holds emails and names of people who signed up, and key fingerprints, never keys.

## Access that follows payment: /webhooks/stripe

Every Build Room payment passes through the one Stripe account, whichever tool took it: Stripe subscriptions (made in Stripe or by GoHighLevel) arrive as invoices, and Keap's own recurring charges arrive as charges named "Purchase of The Build Room via Keap". Stripe sends those events to `/webhooks/stripe`, and `billing.py` keeps what they say in `billing.json` on the data volume.

| Payment event (Build Room only) | Effect |
|---|---|
| Invoice paid | Active; paid through the end of the paid period |
| Build Room charge succeeded (Keap) | Active; paid through 31 days on, or 365 days for a charge of $997 or more |
| Invoice or charge failed, subscription past due | No change. Stripe and Keap retry; access ends `grace_days` after the paid-through date if none succeeds |
| Subscription cancelled, or unpaid after its retries | Lapsed at once |
| Full refund or dispute of a Build Room charge | Lapsed at once |

- **Modes** (`BUILDROOM_BILLING_MODE`): `observe` (default) records everything and changes no one's access; `enforce` lets payments decide; `off` ignores events. Start in `observe`, check `/admin` for a week, then switch.
- **Which payments count:** `BUILDROOM_STRIPE_PRODUCTS` (Build Room product IDs, comma-separated) and `BUILDROOM_CHARGE_MATCH` (default `The Build Room`, matched against a charge's description; "The Build Lab" does not match).
- **Who is who:** the payment's email, or a Stripe customer already linked to a member. A payment that matches no member gives no access and waits under "Needs a look" on `/admin`, with a button to link that Stripe customer to a member.
- **Manual:** a member marked Manual on `/admin` (comped, staff, bundles) is never changed by payments.
- **Signed events only:** `STRIPE_WEBHOOK_SECRET` is the endpoint's signing secret. Without it the webhook answers 503; a wrong signature, or one over five minutes old, is refused. Each event is handled once, and an older event arriving late never undoes a newer one.
- **Optional `STRIPE_API_KEY`** (a restricted, read-only key): looks up a customer's email or a disputed charge when the event does not carry it, and powers the one-off sync.
- **`BUILDROOM_BILLING_URL`:** a card-update link added to the message a member sees when payment stopped their access.
- **New buyers (off unless switched on):** with `BUILDROOM_BILLING_PROVISION=on` and enforce mode, a first payment from someone who is not on the member list creates their access. `BUILDROOM_CHECKOUT_SKUS` names the payment-link offers that count and the days each buys (`studio_month:31,studio_year:365`, matched against `offer_sku` in the Checkout session's metadata). The buyer gets their link two ways, and both can be on: `BUILDROOM_WELCOME_HOOK_URL` (an https address the connector posts `{email, name, link, start_url}` to, for a mail tool to send), and the page `/welcome?session_id={CHECKOUT_SESSION_ID}`, which a payment link can send the buyer to after paying. A key is sent or shown once and never stored. A new buyer whose link has not gone out is marked on `/admin` under Payments. With `GHL_TOKEN` (a GoHighLevel private integration token with `contacts.write` and `conversations/message.write`) and `GHL_LOCATION_ID` set, the connector emails the link itself through GoHighLevel, and the hook is only a fallback. `Email a new link` on `/admin` sends a fresh link the same way and stops the old one.
- **One-off sync before switching on:** `python3 billing.py sync --members members.json --data-dir /data` prints, for each member, what payments say, and lists members with no Build Room payment at all (mark comped ones Manual). It writes nothing without `--apply`.

Stripe endpoint settings: URL `https://connector-production-caa1d67a.up.railway.app/webhooks/stripe`; events `invoice.paid`, `invoice.payment_failed`, `customer.subscription.updated`, `customer.subscription.deleted`, `charge.succeeded`, `charge.failed`, `charge.refunded`, `charge.dispute.created`.

## How members connect

**Claude desktop or claude.ai** (paid plans): Customize (or Settings), Connectors, Add custom connector, paste their link, choose "No sign in" if asked, then Add or Connect. A member who opens the link in a web browser instead sees a page explaining these steps; the page never shows the key and is the same for any link. The link:

```
https://YOUR-HOST/mcp/<their key>
```

**Claude Code:**

```
claude mcp add --transport http buildroom https://YOUR-HOST/mcp --header "Authorization: Bearer <their key>"
```

**Codex:** add it as a remote MCP server in Codex's settings with the same URL and header. Not yet tried; confirm it with one pilot member before promising it.

## Checked

- `python3 buildroom/tests/connector/run_tests.py`: 188 checks (protocol, every membership rule, key rotation, path safety, logs carry no keys, every payment rule above).
- The official MCP Python client connects with the key in the header and with the key in the link, lists the tools, starts a session, loads a reference, and is refused a path outside a session.
- Claude Code's `claude mcp add` and `claude mcp list` report it connected with a good key and refuse a wrong one.
- Live on Railway (2026-11-10): the same checks pass against the Railway address, and the owner connected it in Claude desktop as a custom connector.

## Before full launch (not in the pilot)

1. **Sign-in instead of keys.** The link with a key in it is a pilot shortcut: anyone holding the link gets in until the key is replaced. Full launch adds a proper sign-in (OAuth with the member's email), which Claude's connectors support.
2. **GoHighLevel as the membership source**, once the member data is cleaned up: one tag or field meaning "current Build Room member". Payments now set access directly through Stripe (above), so this is about one shared member list, not about payment.
3. **The local kit**: the scripts members run on their own computer, shipped rarely, with the safe `update.sh` / `update.ps1`.
