# Loading the build into the member's GoHighLevel account

_Added 2026-12-31._

After the drafts pass their check, this puts the emails, texts and social posts into the member's own GoHighLevel account, as real automations, all switched off. The member reads them, then switches on what they want.

**Beta.** GoHighLevel opened automation building to tools like this on December 18, 2026. This was built from GoHighLevel's own documentation and tested against a stand-in for an account. Until it has been run on a real account, say so if the member asks, and check the first automation with them in their account before you call it done.

## What goes in

- **Automations, as drafts:** one for each message sequence, in a folder named "Your Build". Each starts when a contact gets its tag, sends its emails and texts with the waits between them, and stops when the person replies.
- **Social posts, as drafts** in Social Planner. The member picks the account, the picture and the day.
- **One pipeline** and the tags the automations start on.

It never publishes, sends, posts, enrolls a contact, changes or deletes. What is already in the account under the same name is left as it is.

## 1. Write the build file

Write `autopilot/ghl/build.json` from the finished drafts:

```json
{
 "business": "the name people know them by",
 "from_name": "the name their emails come from",
 "approved": "",
 "pipeline": {"name": "New clients", "stages": ["New", "Talking", "Call booked", "Client", "Not now"]},
 "sequences": [
  {"name": "Welcome", "tag": "asked-for-checklist", "stop_on_reply": true,
   "messages": [
    {"channel": "email", "subject": "...", "body": "..."},
    {"wait": {"value": 2, "unit": "days"}, "channel": "text", "body": "..."}
   ]}
 ],
 "social": [{"text": "..."}]
}
```

- **Emails** come from the drafts that own them: the welcome sequence (Funnel Map), the delivery email (Lead Capture), the follow-up after a call and after a no-show (Decision Machine). Copy them. Do not write new ones here.
- **Texts** are the one thing written here, because no draft holds them. At most two in a sequence, each a short, plain nudge that repeats something the emails already say: no new claim, price or promise. The first text in a sequence names the business and ends "Reply STOP to opt out." Under 320 characters.
- **Social posts** come from the lead gen draft when its module is content. Otherwise write up to five from the approved positioning and the avatar's own problems, with no made-up story, result or number. They are drafts like everything else.
- **First names** are written `{{contact.first_name}}`. Waits are whole numbers of `minutes`, `hours` or `days`. Every message after the first needs one.
- **Nothing says "today".** Messages go out from 8 in the morning to 8 at night, account time, so one that starts in the evening arrives the next morning.
- **Someone just starting has no clients.** Never write as if they do: no "my clients tell me", no counts, no results.
- Leave out any message that still has a `[needs you: ...]`. Say which ones were left out, and what the member would have to give for them.

`ghl_build.py check autopilot/ghl/build.json` holds every message to the same rules as the drafts, and says what to fix. Read every `LOOK` line. `approved` stays empty until step 2.

## 2. Show them everything, once

`ghl_build.py page autopilot/ghl/build.json autopilot/ghl/Whats_Going_In.html` makes one page with every message in full. Give the member the page and ask one question: **"Shall I load these into your GoHighLevel account, switched off?"** On a yes, write their words into `approved`. A change they ask for is made in the build file, and the page is made again.

## 3. Load it

**Which way in.** Use the first that works:

1. **GoHighLevel's own connector in Claude** (no key). If tools named `list_locations`, `search_operations`, `describe_operation` and `execute_operation` are there, it is connected. If not, and the member uses Claude, walk them through it once:
   - In Claude: **Settings**, then **Connectors**, then **Add custom connector**. Name: GoHighLevel. Address: `https://services.leadconnectorhq.com/mcp/anthropic/v2`.
   - Press **Connect**, sign in to GoHighLevel, and choose **only their own account**.
   - Start a new chat, and say "Load my build into GoHighLevel".
2. **Their saved key** (ChatGPT, Codex, or if they prefer it): "Add my GoHighLevel key", then `ghl_build.py push autopilot/ghl/build.json`. That names the account and changes nothing. Say the account's name, get a yes, and run it again with `--yes`. The integration needs View and Edit Workflows, View and Edit Tags, View Opportunities, Create Pipelines, and View and Edit Social Planner Posts, besides what the Key Ring already asks for.

**The switch in their account.** Automations can be built only when **Settings, then Labs, then Workflows API & MCP** is on. It can take 15 minutes. Ask them to turn it on before you start.

**Through the connector,** the script decides each call and you make it, one at a time:

1. Call `list_locations`. With more than one account, ask which. Say the account's name and get a yes.
2. `ghl_build.py next autopilot/ghl/build.json --location <id>` prints one call: method, path, version and body. Find the matching operation (`search_operations`, `describe_operation`), and run it with exactly that body. Change nothing in it.
3. Save the whole answer to a file and run `ghl_build.py did autopilot/ghl/build.json <key> --answer <file>`. For the call named `shapes`, run `ghl_build.py shapes autopilot/ghl/build.json --from <file>` instead; it must be the detailed answer, with each step's `fields`.
4. Go back to 2 until it prints `DONE`.

If an answer never came back, do not make the call again. Run `ghl_build.py recheck autopilot/ghl/build.json`, then `next`: it looks in the account first. If it prints `STOP`, something may be on: tell the member at once, and have them switch it off.

## 4. Close

`ghl_build.py report autopilot/ghl/build.json` writes `GHL_Build_Report.md`. Tell the member in three lines: what is in their account, that all of it is off, and the first thing to do (open Automation, then the folder "Your Build", and read the first one).

Texts need a phone number, carrier registration in the account, and people who said yes to texts: an optional phone field and a box to tick on the sign-up form. Say this plainly. Until it is approved, the emails work and the texts wait.
