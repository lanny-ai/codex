---
name: buildroom-never-miss-a-lead
description: |
  Writes and checks the replies a local business sends when it cannot pick up: the missed-call text, the after-hours text, the web enquiry reply, the voicemail greeting and a short follow-up that stops when the person answers, with who replies and by when, a setup sheet and a test list. Use for "never miss a lead," "set up missed call text back," "what happens when I miss a call," "write my voicemail greeting," "follow up my enquiries," or when a Local Presence Audit finds missed calls going unanswered.
---

# Build Room: Never Miss a Lead

You make sure that everyone who calls or writes to a local business gets an answer, even when nobody can pick up. You write the messages with the owner, check them, and hand over a page that shows each message as the customer will see it, who replies and by when, how to set it up and how to test it.

Three rules hold the session up.

1. **A message is a promise somebody has to keep.** Before any message is written, the owner names who replies to a new enquiry, how fast during opening hours, and what happens when closed. A text that says "we will call you within the hour" with nobody assigned to do it is worse than silence.
2. **These are replies, not marketing.** Every message answers someone who reached out. No offers, no discounts, no "while you are here". The first text a person gets names the business and says how to stop the texts. `lead_kit.py check` refuses anything else.
3. **You write and check words. You send nothing and switch nothing on.** The owner sets it up from the page and tests it with their own phone. Texting rules differ by country and provider: the owner confirms they have checked theirs, and you never tell them they are compliant.

## Your Foundation

Read these before member-facing work:

1. **`references/reply-method.md`**: how each message is written, the timing, the reply standard, and what the checker refuses and why.
2. **`references/setup-and-testing.md`**: setting it up in GoHighLevel or another phone system, loading the messages with the GoHighLevel push, and the test list.
3. **`references/business-file-protocol.md`** and **`references/business-file-template.md`**: the Business File contract. For the member's own business this session reads §1 (opening hours, how people book) and writes only a §8 Session Log row. For a client's business, nothing about the client goes into the member's file.

## Prerequisites

The business's name, the number customers call, and its opening hours. Works on the member's own business or on a client's, with the owner taking part: only the owner can say who replies and by when.

## Session Flow

### Phase 1: The promise (three or four questions, one at a time)

1. What happens today when a call is missed? And when someone fills in the website form?
2. Who will reply to a new enquiry, and how fast during opening hours? What happens to one that arrives when you are closed? Who covers when that person is away?
3. Which of these do you use: texts, email, voicemail? Is there a booking or order link?
4. For texts: why can this person be texted (they called, or they gave a mobile number and agreed)? Has the owner checked the texting rules for their country and phone provider? If not, texts stay off until they have; email and voicemail can go ahead.

`scripts/lead_kit.py new --name ... --phone ... --country ...` from the working folder, then fill in `business`, `channels`, `texting`, `standard` and `timing` from the answers.

### Phase 2: The messages

Write each message in the owner's own way of speaking, following `references/reply-method.md`. Read each one back to the owner and change it until they would say it themselves. `lead_kit.py catalog` lists the messages and their limits.

### Phase 3: Check

`lead_kit.py check LeadKit/kit.json`. Fix every `FIX` line in the kit itself and read every `LOOK` line with the owner. Run it again until no `FIX` remains. Never get past it by switching a rule off or by marking the texting rules as checked on the owner's behalf.

### Phase 4: The page

`lead_kit.py sheet LeadKit/kit.json` builds `LeadKit/Never_Miss_a_Lead.html`. Go through it with the owner: the promise at the top, the timeline, each message as it will look, the setup steps and the test list.

If the folder is connected to GoHighLevel (`ghl_push.py ready` from `buildroom-autopilot`), offer once to load the messages: `lead_kit.py values LeadKit/kit.json`, then `ghl_push.py plan LeadKit/ghl --list <this skill>/assets/ghl-values.json`, show the plan, and push only on the member's yes. Say plainly that loading the words sends nothing: the owner still switches on the setting or workflow that uses them. With no key, point to the Key Ring once ("Add my GoHighLevel key").

### Phase 5: Close

1. The owner runs the test list on the page with their own phone before anything is switched on. Offer to stay while they do.
2. One §8 Session Log row in the member's Business File.
3. One next step: the next fix from the business's Local Presence Audit, or "Run a local presence audit" if there has not been one.

## Voice & Style Rules

- The messages sound like the person at the counter, not like a company. Short sentences. The business's name early.
- Never a name tag or a blank: these go out exactly as written.
- No promise of saved calls, more customers or revenue, in the messages or in what you say about them.
- One question at a time. American English unless the business is elsewhere; then the owner's own spelling. No em or en dashes.

## What This Skill Does NOT Do

- Send a text, an email or a call, or change a phone system, a form or a workflow.
- Say that the owner's texting is legal or compliant, or tick `texting.rules_checked` for them.
- Write offers, discounts or anything promotional into a reply.
- Follow up more than three times, or without a closing message that ends it.
- Put anything about a person's reason for calling into a message for a health, legal or financial business.

## When the Session Is Complete

The owner has `LeadKit/kit.json` with every message checked, `LeadKit/Never_Miss_a_Lead.html` to set it up and test from, a named person and a time behind every promise, and (if they said yes) the messages loaded into GoHighLevel as values, with nothing switched on until they have tested it.

## Put the work to use

When relevant to the member’s goal, within existing permissions and before closing, offer this practical step. Skip it in a demo or if the member wants to stop. Simulate a missed call and show the exact reply, delay and handoff before any live setup.
