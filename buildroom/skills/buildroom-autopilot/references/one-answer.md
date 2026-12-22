# One answer across many drafts

Several drafts are waiting for the same thing: a booking link, a phone number, a price. The member answers once, sees exactly what would change, says yes, and it is filled in everywhere. They can take it back.

Set up on this computer: `scripts/answer.py`

Where no command follows this page, load that script with `buildroom_get_file` and save it as `buildroom-autopilot/scripts/answer.py`. Run it from the folder that holds the Business File (`py` in place of `python3` on Windows). In a chat with no folder, make the change by hand in the drafts they paste, and show it before they use it.

1. **Which answer.** `python3 buildroom-autopilot/scripts/answer.py list` shows what is asked for most, in the drafts' own words. Ask for that one: "Six of your drafts need a booking link. What is it?" If they do not have one, say what would do for now (an email address to reply to), and let them choose. Never make one up.
2. **Preview.** `answer.py preview --for "A booking link" --answer "https://..."`, with single quotes around the answer on a Mac when it holds a `$` or `!`, or `--answer-file`. Show them, plainly: which drafts change, the blank line in their Business File if it is listed, and what is held.
   - **HELD** drafts are not touched. A different link is already there, and it may be on purpose. Ask about each; if they want it filled in too, preview again with `--include`.
   - **SIMILAR** is the same need in other words. If they say it is the same, preview again with `--also`.
3. **Their yes** to that list, in their own words. Then the same command with `apply` and `--approve ID`. If it stops because something changed, show the new preview and ask again. Never reuse a yes.
4. **After.** Record it for later sessions (`autopilot.py decide --key booking --value "..."` for a booking link). Run `drafts.py check`, then build the report and Your Build again. Offer one draft to read now. It is filled in, not live.
5. **"Undo that."** `answer.py undo`. A draft they edited since keeps their edit, and you say which.

This only fills a marked gap. It is not a yes to send, publish or spend.
