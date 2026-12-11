# GoHighLevel setup for Command Day

Only for a member who uses GoHighLevel. A member without GoHighLevel uses every other part of this tool. Every feature below is new and has not yet been run on a real account: treat each one as test first, and try it once with the member watching.

## 1. The key

Command Day uses the one GoHighLevel key the Key Ring already saved ("Add my GoHighLevel key"): GHL_TOKEN and GHL_LOCATION_ID in the member's `.env`. Never ask for a key, a password or a token in the chat. Never open `.env` with file tools.

## 2. Permissions, added only for the feature the member chooses

In GoHighLevel: Settings, then Private Integrations, then edit the Build Room integration the Key Ring made. Turn on only what the chosen feature needs, then save. The key stays the same.

| Feature | Permissions (as the screen names them) |
|---|---|
| Read the day from the GoHighLevel calendar | View Calendars, View Calendar Events |
| Add focus blocks to the member's own time | Edit Calendar Events |
| Start one of the member's workflows for one contact | View Workflows, View Contacts, Edit Contacts |
| Create a GoHighLevel task | View Contacts, Edit Contacts |

Read first: start with the calendar read. Add the write permissions only when the member chooses that feature. If a command says a permission is missing, it names it; add that one and run the command again. The permission names follow GoHighLevel's pattern and are test first.

## 3. The member's user id (for focus blocks, and to assign tasks to them)

A focus block goes on the member's own time, which GoHighLevel knows by their user id. In GoHighLevel: Settings, then My Staff (or Team), open the member's own name, and copy the user id shown there. Then run `python3 <skill>/scripts/ghl_day.py save-user-id <id>` from the folder that holds the Business File and `.env`. It changes one line in `.env` and prints only "Saved GHL_USER_ID". Test first: the place of the id on the screen can differ by account.

## 4. The member's own contact (for their own tasks)

A GoHighLevel task sits on a contact. For the member's own work, use a contact for the member themselves: find it with `python3 <skill>/scripts/ghl_day.py contacts --query-file command-day/inbox/contact.txt` (the member's name on the first line), then run `python3 <skill>/scripts/ghl_day.py save-self-contact <id>`. It prints only "Saved GHL_SELF_CONTACT_ID".

## 5. Workflows the member can hand work to

Command Day never builds a workflow, and it cannot see a workflow's steps. A workflow can be started only when:

1. The member lists it in Business File §26 *Automations I can hand work to*, with what it does in their own words, such as `New inquiry welcome · sends my welcome email and a link to book a call · GoHighLevel workflow`.
2. It is published in GoHighLevel (`ghl_day.py workflows` shows the status).
3. The member picks one contact by name.

The preview quotes the member's description and says plainly that the script cannot see the steps. Undo is by hand: remove the contact from the workflow in GoHighLevel. When the member wants a workflow to start on its own for every new lead, that is a trigger set once inside GoHighLevel, not something Command Day runs: `delegation.md` section 4 has the words to say.

## 6. Every write: preview, then yes

`block`, `enroll` and `task` without `--yes` read GoHighLevel and print the plan: "Nothing was changed". The member says yes in their own words, the yes is recorded with `day_log.py approve`, and only then the same command with `--yes`. A changed item needs a new yes. A second run is refused as already done. After an unclear answer, the member looks in GoHighLevel, the list is shown again (`day_log.py day`) and a new yes is recorded before anything is tried again. `--yes` is for a live session, never a scheduled run.
