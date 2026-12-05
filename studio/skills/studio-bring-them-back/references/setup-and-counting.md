# Bring Them Back: setting it up and counting

`comeback.py sheet` puts these steps on the owner's page. This file is for the session.

## What the session can and cannot do

The session writes the messages, checks them, builds the page and, on the builder's yes, loads the words into GoHighLevel as custom values. It never sees the customer list, never builds a campaign and never sends.

## Loading the messages into GoHighLevel

1. `comeback.py values ComeBack/kit.json` writes `ComeBack/ghl/custom_values.json`. It refuses while the checker has a `FIX`.
2. From `studio-autopilot`: `scripts/ghl_push.py ready`, then `scripts/ghl_push.py plan ComeBack/ghl --list <bring-them-back>/assets/ghl-values.json`. Show the builder.
3. On their yes: `scripts/ghl_push.py push ComeBack/ghl --list ... --yes`.
4. Each message is a custom value named `br_btb_...`, usable in an email or workflow as `{{ custom_values.br_btb_win_back_body }}` and so on. The footer is `br_btb_footer`.

Loading the words reaches no customer. Say that in those words. With no key, point to the Key Ring once: "Add my GoHighLevel key".

## Building it, in GoHighLevel

These are the places as last known. Menu names move; if one is not where this says, tell the builder and help them look, do not guess. None of this has been confirmed against a live account by AI Momentum Studio.

- **Who gets it:** a Smart List in Contacts, filtered to the customers the campaign's `who` describes.
- **Seasonal messages:** an email campaign sent to that list in its month.
- **Always-running messages:** a workflow per message. Thank-you: starts when a job or appointment is marked done. Reminder and win-back: wait the set number of days since the last visit, and stop if they have booked.
- **Unsubscribe:** GoHighLevel adds its own unsubscribe link to marketing email. The footer still says how to stop in plain words.

Leave every workflow in Draft until the test sends are done.

## Another system

Square, Mailchimp, a booking system or a till: most have "campaigns" or "automations". The page gives the owner the words; they paste them where their system asks.

## The test sends

1. To the owner alone. Read it on a phone. Press the link. Press unsubscribe and see that it works.
2. To ten customers. Wait a day.
3. To the list.

## Counting

`counting.what` and `counting.who` are on the page. Keep it to something the owner can actually count: orders that mention the email, bookings from the link, people who replied. Count for a month before changing a message. Never tell the owner what number to expect.
