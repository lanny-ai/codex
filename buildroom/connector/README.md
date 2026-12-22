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
| `buildroom_get_file` | One reference or script file of a session (listed files only). A reference with a line `` Set up on this computer: `scripts/name.py` `` comes with the one command that saves that script |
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
- **Set `BUILDROOM_DOWNLOAD_SECRET`** to a random value of 32 characters or more (for example `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`). It signs the short-lived set-up passes that sessions such as Command Day and the YouTube Engine hand out (`/dl/...`, good for 30 minutes). Without it, or with a value shorter than 32 characters (the server warns once in its logs and ignores it), each process makes its own random secret: every redeploy, and a second replica, then makes the set-up commands already handed out stop working (members see "Set up stopped" and start the session again). A pass carries an HMAC of the member's key fingerprint, never the key or the fingerprint itself.

## Sign-up for a live session: /join and /admin

`/join` is a page members open themselves. They enter their name, their Build Room email and the room code the host announces.

- **Pre-approved email** (on `BUILDROOM_PREAPPROVED`, a list of sha256 fingerprints of lowercase emails, built from the payment review): their personal link appears at once, with the setup steps.
- **Anyone else**: a request waits on `/admin`. Once approved, they come back to `/join`, enter the same email and get their link. "Approve and get link" gives you a link to send by hand.
- Someone already on the host's member list is told to use the link they were given. A member who signs up again is told their link still works and is asked before it is replaced; only "I lost it. Give me a new link" makes a new one and stops the old one. Someone whose access was stopped on `/admin` cannot get it back by signing up again.
- Sign-up closes after `BUILDROOM_JOIN_UNTIL` (UTC) or when `BUILDROOM_JOIN_CODE` is removed. Approvals and links keep working after it closes.
- The join page, the page a link opens in a browser, the sign-up messages and the connector's refusals follow `?lang=es` (or the browser's Accept-Language) and end with where to get help: "Reply to any email from Lanny, or ask in the Build Room community." **`BUILDROOM_SUPPORT_EMAIL`**, when set to an address, adds an "Or email" line with that address there and on the Start Here page and the guide; when not set, nothing extra shows. No address is kept in the code.
- A key the connector does not recognize (an old link after a new one was made, or one typed wrong) can still connect, and every tool call answers with what to do: get a new link at `/join`, or the help line. No session content is served to it, and nothing about any member is said.
- `/admin` takes the admin key (only its sha256 is stored, in `BUILDROOM_ADMIN_KEY_SHA256`). It lists requests and sign-ups, and can approve, decline, or stop someone's access.
- Sign-ups and requests live in `signups.json` in `BUILDROOM_DATA_DIR`, a Railway volume mounted at `/data` (with `RAILWAY_RUN_UID=0` so the service can write to it). It holds emails and names of people who signed up, and key fingerprints, never keys.
- **Test accounts.** Your own accounts and demo accounts can be marked as test accounts with the "Mark as test" button on the host dashboard, or `POST /admin/api` with `{"email": ..., "decision": "test"}` (`"untest"` counts it again). The mark is kept in `signups.json`: on the member's entry for a sign-up, or in its `test_accounts` list for someone on the host's own list. A test account is left out of every count on the dashboard and in the digest, and out of the combined results members see; the dashboard says how many are left out.

## How sessions are counted

`buildroom_start_session` hands each run of a session a run id (eight random hex characters) and the step ids that session reports; `buildroom_report` takes the run id back with the event (`finished`, `paused`, `handed-off` or `stopped`) and the step id. Both usage lines carry the run id, and a short sha256 tag of the client's `Mcp-Session-Id` when the client sends one, so lines from one conversation can be tied together. The step ids live in one table, `STEPS` in `usage.py`; any other label is accepted and counted as `other`. The dashboard's "How sessions end" view rebuilds runs from the lines (`usage.runs()`): a start of the same session within 48 hours with no report since is a resume, and so is one within 14 days of a pause; a session that starts another one in the same conversation hands over; a run with no report whose last start is under 24 hours old is in progress, not a drop-off. Older lines with no run id are matched by member, session and time.

## How members connect

**Claude desktop or claude.ai** (paid plans): Customize (or Settings), Connectors, Add custom connector, paste their link, choose "No sign in" if asked, then Add or Connect. A member who opens the link in a web browser instead sees a page explaining these steps; the page never shows the key and is the same for any link. The link:

```
https://YOUR-HOST/mcp/<their key>
```

**Claude Code:**

```
claude mcp add --transport http --scope user buildroom https://YOUR-HOST/mcp --header "Authorization: Bearer <their key>"
```

`--scope user` makes it work in every folder. Without it, `claude mcp add` adds the server only for the folder it was typed in.

**Codex:** add it as a remote MCP server in Codex's settings with the same URL and header. Not yet tried; confirm it with one pilot member before promising it.

## Checked

- `python3 buildroom/tests/connector/run_tests.py`: 52 checks (protocol, every membership rule, key rotation, path safety, logs carry no keys).
- The official MCP Python client connects with the key in the header and with the key in the link, lists the tools, starts a session, loads a reference, and is refused a path outside a session.
- Claude Code's `claude mcp add` and `claude mcp list` report it connected with a good key and refuse a wrong one.
- Live on Railway (2026-11-10): the same checks pass against the Railway address, and the owner connected it in Claude desktop as a custom connector.

## Before full launch (not in the pilot)

1. **Sign-in instead of keys.** The link with a key in it is a pilot shortcut: anyone holding the link gets in until the key is replaced. Full launch adds a proper sign-in (OAuth with the member's email), which Claude's connectors support.
2. **GoHighLevel as the membership source**, once the member data is cleaned up: one tag or field meaning "current Build Room member", ideally set by payments.
3. **The local kit**: the scripts members run on their own computer, shipped rarely, with the safe `update.sh` / `update.ps1`.
