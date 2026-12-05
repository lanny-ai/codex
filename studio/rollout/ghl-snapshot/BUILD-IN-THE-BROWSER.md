# Building the snapshot with Claude driving the browser

GoHighLevel has no API for funnels, pages, forms, calendars or workflows, so the snapshot is built by hand in the web app. Claude can do that clicking, but only in a session that can reach a browser signed in to GoHighLevel: the Claude desktop app with Claude in Chrome, on the computer where the owner is signed in. A cloud session cannot.

## Before starting

1. Decide which sub-account is the template. A new, empty sub-account named `AI Momentum Studio Template` is safest. Do not build in a client's account.
2. Sign in to GoHighLevel in Chrome on that computer and open the template sub-account.
3. Open the Claude desktop app in the folder that holds this repository, with the Chrome extension connected.

## The prompt to paste

```
Build the AI Momentum Studio GoHighLevel snapshot in the sub-account that is open in my Chrome, following
studio/rollout/ghl-snapshot/SNAPSHOT-SPEC.md exactly. Read the whole spec first.

Rules:
- Work only in the sub-account named "AI Momentum Studio Template". If a different account is open, stop and tell me.
- Follow the spec's "Rules for the build". Everything stays a draft: no workflow is published, no page is
  connected to a domain, nothing is sent, no SMS anywhere.
- Never type a password, a card number or an API key. If a sign-in or a billing screen appears, stop and tell me.
- Do the spec's "To verify in a test account" checks first, in order, starting from number 2 (number 1 is done:
  the API creates and updates custom values with View and Edit Custom Values). Report each result. If check 4
  or 5 fails for email bodies, stop and tell me before building further.
- Then build in this order: custom values, form, calendar, pipeline, tags, custom field, email templates,
  funnel pages, workflows.
- After each of those nine parts, stop and show me what you made, and wait for my go-ahead.
- Do not create the snapshot itself or share it. I will do that after the spec's final checks.
- Keep a running list in studio/rollout/ghl-snapshot/BUILD-LOG.md of what was built, what was verified,
  and anything in the spec that turned out to be wrong.
```

## What stays with the owner

- Creating the snapshot from the finished template account and sharing its link.
- The final checks in the spec under "Checking the snapshot before it is shared".
- Anything on a billing or sign-in screen.
