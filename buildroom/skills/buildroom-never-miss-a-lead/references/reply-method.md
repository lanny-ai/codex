# Never Miss a Lead: writing the replies

A local business loses enquiries in three places: the phone rings out, the website form goes to an inbox nobody is watching, and the first reply is never followed by a second. This session closes all three with words and a named person, not with software.

A 2026 report by Quo on more than sixteen million calls found most missed business calls are never called back. Use that as the reason to do this, never as a promise of what the business will gain: nobody can say how many callers a text will keep.

## The reply standard comes first

Fill `standard` before any message:

- **Who replies** to a new enquiry. A name or a role the owner can point at.
- **During opening hours:** how fast. "Within one working hour" is strong and usually keepable. "Immediately" is not.
- **When closed:** what happens to an enquiry that arrives overnight. "First thing the next morning we are open, by 9am."
- **If that person is away:** who covers.

`business.reply_promise` is the same promise in the words the messages use. Every message that mentions a time must match it.

## The messages

`lead_kit.py catalog` lists them. What each one has to do:

| Message | What it does | Notes |
|---|---|---|
| Missed-call text | Tells a caller they were not ignored, and gives them a way to say what they need without calling again. | Goes within a minute or two. Names the business. Says how to stop texts. |
| After-hours text | Says the business is closed, when it opens, and that their message will be seen first. | Same rules. Give the opening time in the owner's words. |
| Web enquiry text | Confirms the form arrived and when a person will reply. | Only to someone who gave a mobile number and agreed to be texted. |
| Web enquiry email | The same, with room for one useful link. | A subject a person would write: "We got your message". |
| Voicemail greeting | Says who they reached, asks for a name and what they need, says when they will hear back. | Under 75 words, about half a minute. The owner records it themselves. |
| Follow-ups (up to three) | A nudge if there has been no reply. | Days in rising order, none past day 14. Each one shorter and lighter than the last. |
| Closing message | Ends it politely and leaves the door open. | No pressure. Required whenever there are follow-ups. |

## What the checker refuses, and why

- **A text that does not name the business.** From an unknown number it reads as spam.
- **A first text with no way to stop.** "Reply STOP to opt out" or the owner's own words containing STOP.
- **Anything promotional in a text:** sale, discount, percent off, special offer, deal, coupon, limited time. A reply to a missed call is permitted in most places where an advert is not.
- **A name tag or a blank.** No `{first_name}`, no brackets. The caller's name is not known, and a broken tag is worse than no name.
- **A link that is not the business's own booking link,** or more than one link.
- **A promise it cannot keep:** guarantee, best price, cheapest.
- **Pressure in the closing message:** last chance, final notice, urgent.
- **More than three follow-ups,** or one after day 14.
- **Texts switched on while `texting.rules_checked` is false.** Only the owner can make it true, after checking. Until then, set `channels.text` to false and carry on with email and voicemail.

It flags, without refusing: a text over 160 characters (it sends as two), a missed-call delay over two minutes, and a regulated business.

## Regulated businesses

For a health, legal or financial business, set `business.regulated` to true. No message mentions why the person called or anything about their situation. The owner checks their own profession's rules before anything is switched on; say so, and do not interpret those rules for them.

## Outside the United States

The words and the checker work anywhere. Opt-out wording, sender registration and permitted hours differ by country. Ask the owner what their provider requires and use their wording; the checker only requires that the first text contains STOP.
