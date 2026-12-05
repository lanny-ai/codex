# Never Miss a Lead: setting it up and testing it

`lead_kit.py sheet` puts these steps on the owner's page. This file is for the session.

## What the session can and cannot do

The session writes the messages, checks them, builds the page and, on the builder's yes, loads the words into GoHighLevel as custom values. It cannot switch on a phone setting or build a workflow, and it never tries to. The owner does that from the page.

## Loading the messages into GoHighLevel

1. `lead_kit.py values LeadKit/kit.json` writes `LeadKit/ghl/custom_values.json`. It refuses while the checker has a `FIX`.
2. From `studio-autopilot`: `scripts/ghl_push.py ready` says whether the folder is connected. If it is, `scripts/ghl_push.py plan LeadKit/ghl --list <never-miss-a-lead>/assets/ghl-values.json` shows what would be added or changed. Show the builder.
3. On their yes: `scripts/ghl_push.py push LeadKit/ghl --list ... --yes`. It reads the values back and reports.
4. Each message is now a custom value named `br_nml_...`, usable in a workflow or a setting as `{{ custom_values.br_nml_missed_call_text }}` and so on.

Loading the words sends nothing. Say that in those words.

With no key, point to the Key Ring once: "Add my GoHighLevel key" (`references/key-ring.md` in `studio-os`).

## Switching it on, in GoHighLevel

These are the places as last known. Menu names move; if one is not where this says, tell the builder so and help them look, do not guess. None of this has been confirmed against a live account by AI Momentum Studio.

- **Missed-call text:** Settings, Business Profile, Missed Call Text Back. Paste the message, or use the custom value.
- **After-hours text:** the business-hours setting, so the after-hours message goes out only when closed.
- **Web enquiry reply:** a workflow that starts on Form Submitted and sends the email and the text.
- **Follow-ups:** one workflow: wait until the day, check whether they replied, send the next message; end with the closing message. It must stop the moment the person replies.
- **Voicemail greeting:** recorded by the owner in the phone settings.

Leave every workflow in Draft until the test list is done.

## Another phone system

Most business phone systems have a setting called "missed call text back" or "auto reply to missed calls", a business-hours setting, and a voicemail greeting. The page gives the owner the words; they paste them where their system asks.

## The test list

The owner runs it with their own phone before anything is live: ring out and hear the greeting; get the text within the time set; try again out of hours; fill in the form; reply STOP; reply to a follow-up and see the rest stop; confirm the named person knows what is being promised. If a step fails, it is fixed before the next one is switched on.
