# GoHighLevel endpoints Command Day uses

Every call `scripts/ghl_day.py` makes, as GoHighLevel's public API reference documented it on the day it was checked. A test reads the table below and compares it with `ENDPOINTS` in the script: a call the script makes must be here. Last checked December 10, 2026 by the builder, from each reference page's Markdown copy at marketplace.gohighlevel.com/docs (the same text the site shows). None of these has been run against a real sub-account yet, so `ghl-setup.md` marks every feature "test first".

## Every request

- Base address: `https://services.leadconnectorhq.com`. The script refuses any other host, except 127.0.0.1 for the test server, and only with `STUDIO_TEST_FAKE_GHL=1` in the process environment. [GoHighLevel official, Dec 10, 2026; https://marketplace.gohighlevel.com/docs/llms.txt]
- Headers: `Authorization: Bearer <the builder's Private Integration key>`, the `Version` each page lists (all seven list `v3`), `Accept: application/json`, and `Content-Type: application/json` on a JSON body. The docs say not to mix versions in one integration; every call here sends `v3`. [GoHighLevel official, Dec 10, 2026; https://marketplace.gohighlevel.com/docs/llms.txt]
- The key: the one Private Integration key the Key Ring saves for every AI Momentum Studio tool. The builder adds the permissions below to that same integration (the key stays the same). [GoHighLevel official, Dec 10, 2026; https://marketplace.gohighlevel.com/docs/Authorization/PrivateIntegrationsToken.md]
- Errors: a 401 or 403 whose message mentions a scope names the missing permission by its Private Integrations label. A 429 is waited out (the `X-RateLimit-Interval-Milliseconds` header) at most twice. Reads are asked again after an error on GoHighLevel's side; a write is never sent twice: after an unclear answer the log records it, and the next try needs the builder to check GoHighLevel and give a new yes. A redirect is never followed, so the key never goes to another address. A 404, 405 or 410 whose message says the address itself is not there ("Cannot POST /...") prints "GoHighLevel has changed this part of its API".

## Confirmed

| Part | Method | Path | Version | Permission | Request fields used | Response fields read | Doc page | Checked |
|---|---|---|---|---|---|---|---|---|
| Calendars | GET | `/calendars/` | v3 | `calendars.readonly` | query `locationId` | `calendars[]`: `id`, `name`, `isActive` | https://marketplace.gohighlevel.com/docs/ghl/calendars/get-calendars | [GoHighLevel official, Dec 10, 2026] |
| Calendar events | GET | `/calendars/events` | v3 | `calendars/events.readonly` | query `locationId`, `startTime` and `endTime` (epoch milliseconds), and one of `userId` (GHL_USER_ID when saved) or `calendarId` | `events[]`: `id`, `title`, `startTime`, `endTime`, `contactId`, `appointmentStatus`, `deleted` | https://marketplace.gohighlevel.com/docs/ghl/calendars/get-calendar-events | [GoHighLevel official, Dec 10, 2026] |
| Block slot | POST | `/calendars/events/block-slots` | v3 | `calendars/events.write` | `locationId`, `assignedUserId` (GHL_USER_ID), `title`, `startTime` and `endTime` (ISO 8601 with the offset) | `id` | https://marketplace.gohighlevel.com/docs/ghl/calendars/create-block-slot | [GoHighLevel official, Dec 10, 2026] |
| Workflows | GET | `/workflows/` | v3 | `workflows.readonly` | query `locationId` | `workflows[]`: `id`, `name`, `status` (`draft` or `published`) | https://marketplace.gohighlevel.com/docs/ghl/workflows/get-workflow | [GoHighLevel official, Dec 10, 2026] |
| Search contacts | POST | `/contacts/search` | v3 | `contacts.readonly` | `locationId`, `pageLimit` 10, `query` (the name) | `contacts[]`: `id`, `firstName`, `lastName` | https://marketplace.gohighlevel.com/docs/ghl/contacts/search-contacts-advanced | [GoHighLevel official, Dec 10, 2026] |
| Add contact to workflow | POST | `/contacts/{contactId}/workflow/{workflowId}` | v3 | `contacts.write` | an empty body (`eventStartTime` is optional and not sent) | `succeeded` | https://marketplace.gohighlevel.com/docs/ghl/contacts/add-contact-to-workflow | [GoHighLevel official, Dec 10, 2026] |
| Create task | POST | `/contacts/{contactId}/tasks` | v3 | `contacts.write` | `title`, `body`, `dueDate` (ISO 8601 with the offset), `completed` false, `assignedTo` (GHL_USER_ID when saved) | `task.id` | https://marketplace.gohighlevel.com/docs/ghl/contacts/create-task | [GoHighLevel official, Dec 10, 2026] |

## What the pages say that the script follows

- **Events.** The page lists appointments between `startTime` and `endTime` for a calendar, a group or a user, and widens the range to whole days in the location's time zone. The script asks for the day before to the day after in UTC, so any time zone's day is inside it, and `day_calendar.py` keeps the builder's own day. Notes, descriptions and addresses in the answer are never kept. Canceled and deleted events are left out.
- **Block slot.** Either `calendarId` or `assignedUserId`, not both; `calendarId` works for event (class) calendars only, and the page says to use `assignedUserId` for personal, round robin and collective calendars, which blocks the host on every calendar they host. A focus block is the builder's own time, so the script sends `assignedUserId` and needs GHL_USER_ID saved. A time without an offset is read as UTC, so every time is sent with the builder's offset. No contact and no attendee is ever sent.
- **Workflows.** Name and status only; nothing here shows a workflow's steps, so a workflow is started only when the builder listed it in Studio File §26 with their own description of what it does, and only when it is `published`.
- **Tasks.** `title`, `dueDate` and `completed` are required. A task sits on a contact: for the builder's own work, their own contact, saved once as GHL_SELF_CONTACT_ID.

## Left out

Not called by the script, on purpose:

- **Any appointment write** (create or update appointment), **Update Block Slot** and **Delete Event**: Command Day never moves, changes or removes an event, its own blocks included. The builder deletes a block by hand; the Today page says how.
- **The setting that skips free-slot checks** on appointments: never sent.
- **Delete Contact from Workflow** and **Delete Task**: undo is by hand in GoHighLevel, with the steps printed after each write.
- **Create Workflow**, **Update Workflow Definition**, **Update Workflow Status** and the other workflow writes: the page marks the workflow API as limited availability, and Command Day never builds or changes a workflow.
- **Messages and the inbox**: Command Day sends nothing.
- **Users** (to look up the user id): left out to keep the key's permissions small. The builder copies their user id once (`ghl-setup.md`) and saves it with `ghl_day.py save-user-id`.
