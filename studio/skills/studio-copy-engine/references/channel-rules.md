# Channel and Proof Rules

Short checks for the channel the piece is written for, plus the proof rules every piece follows. Run the checks before the draft is delivered and say what they found in the draft notes, one line each. These rules sit under the house rules in SKILL.md. They never make a claim bigger; they only decide what is allowed and what is said first. The sources are listed at the end of this file for whoever maintains it. Never put a citation, a rule number or a law's name into the builder's copy, and never present any of this as legal advice: it is what the inbox providers, the ad platform and the regulator publish, in plain words.

## 1. Proof, in every channel

- **Real people, real results only.** A testimonial, a quote, a client story or a result comes from the Studio File, the proof bank (permission `named` or `anonymous`, with a scope that covers this channel) or the builder in this session. Nothing is invented and nothing is borrowed from an example in `kern-framework.md` or `halbert-writing-system.md`.
- **No composites.** A story stitched together from several clients, or a "typical client" who is not one real person, is not used in a draft, even with a label. A testimonial must come from someone who exists and had that experience. Where the structure calls for a story the builder does not have, leave `[PROOF NEEDED: a real client result, with their permission]` and offer the honest stand-ins: the builder's own story, or the method shown step by step.
- **A result shown is read as typical.** When a piece shows one client's result, readers take it as what they will get. Use it only when the builder's typical result is close to it; otherwise say plainly in the copy what most clients get, from the builder's own numbers (§3 *typical result*). If the builder has no typical number, say so in the notes and leave the result out.
- **Numbers and statistics.** Every figure is the builder's own, or comes from a source the builder can show. A figure in a reference example (a percentage, a dollar amount, a count of clients or places) is a placeholder, never a fact to reuse.
- **Value and price.** Never write "a $X value" or "worth $X" for a piece of the offer unless the builder has actually sold that piece on its own at that price. Never compare the price with a "regular price" the builder has not really charged.

## 2. Email

- **Subject and preview, as a pair.** Write the subject line and the preview text (the line most inboxes show after the subject) above the body, every time. The subject earns the open; the preview text finishes the thought and never repeats the subject or says "View in browser". Put the point in the first few words of each, because phones cut both short and where they cut differs by app and screen. One strong pair is the default; two or three only when the builder asks for options.
- **One email, one job.** One call to action: a link or a reply, not both.
- **The subject matches the body.** No "Re:" or "Fwd:" that did not happen, and no subject that promises what the email does not deliver.
- **Sending to a list.** The draft cannot fix the sending setup, but the notes carry a one-line reminder when the builder has not confirmed it. Since February 2024, Gmail and Yahoo hold senders to these rules, and the stricter ones apply to anyone who sends a lot (Gmail counts about 5,000 messages a day to Gmail addresses, once, as enough to be treated that way for good). For a small business that means:
  1. Send from an address at the business's own domain, authenticated in the email tool (SPF and DKIM, and a DMARC record), not from a free gmail.com or yahoo.com address.
  2. Every marketing email has a working unsubscribe: a visible link in the body and one-click unsubscribe in the message header (the email tool adds the header when it is switched on). Unsubscribes are honored within two days.
  3. Email only people who asked to hear from the business, so spam complaints stay far below 0.3% (Gmail recommends under 0.1%).
  4. In the United States, a marketing email also carries the business's physical postal address and an opt-out that is honored within ten business days (the opt-out above already covers that).

## 3. Pages (a landing page, an offer page, a page section)

- **Write the first screen on a phone first.** Before anything else, the top of the page as it shows on a phone, before any scrolling, must say who it is for, what they get, and what to do next: the headline, one line under it, and the button. Attention drops sharply below the first screen.
- **Mark it.** In the draft, put the line `[first phone screen ends here]` after the headline, the line under it and the first button, so the builder can check it on their own phone before publishing.
- **The button says what happens.** "Get the checklist", not "Submit". The call to action appears in the first screen and again after the proof, not only at the bottom.
- **Short paragraphs and real headings**, so the page still makes sense to someone who only scrolls.

## 4. A single ad (Facebook and Instagram)

For one ad's words. A full ad set, with concepts, images, review and launch, belongs to the Ad Studio. Before delivering, check:

1. **Personal attributes.** No line asserts or implies what the reader is: their age, race or ethnicity, religion or beliefs, sexual orientation, gender identity, disability, physical or mental health, vulnerable financial status, voting status, trade-union membership, criminal record, or name. "Business owners over 45 who are tired of chasing leads", "Are you over 45?" and "Drowning in debt?" all fail. Say who it is for by their situation and what they want, without telling the reader what they are: "For owners of established service businesses who want referrals to come in on their own." A passing, general reference to an age group can be allowed, but the safest ad names the situation, not the person.
2. **Claims.** The proof rules above, with no exceptions for the short format. No result the builder cannot back with a real, typical result.
3. **Special categories.** An ad for a job, for housing, or for credit or other financial products, or an ad about social issues, elections or politics, has to be declared as a special category in Meta's ad tool, which limits targeting. Say so in the notes and point the builder to the Ad Studio.
4. **Other platforms.** For an ad on any other platform, tell the builder to check that platform's ad policy before it runs; do not describe a policy from memory.

In the notes, write `Ad policy check: passed`, or the line that was changed and why.

## Sources

For whoever maintains this file. Checked 2026-12-19. Not for builder-facing text.

- Gmail sender requirements, in effect from February 1, 2024: SPF or DKIM for all senders; SPF, DKIM and DMARC, a From domain aligned with SPF or DKIM, and one-click unsubscribe for marketing and subscribed messages from bulk senders (more than 5,000 messages a day to Gmail accounts); spam rate below 0.3%, under 0.1% recommended. Google, *Email sender guidelines*, https://support.google.com/mail/answer/81126
- Gmail FAQ: a sender that meets the bulk threshold once is a bulk sender for good; fulfill unsubscribe requests within 48 hours; one-click unsubscribe is required only for marketing and promotional messages; a gmail.com From address on mail not sent through Gmail is treated as spoofing. Google, *Email sender guidelines FAQ*, https://support.google.com/mail/answer/14229414
- Yahoo sender requirements, enforced from February 2024: SPF and DKIM, a DMARC policy of at least p=none that passes, From alignment, one-click unsubscribe (RFC 8058 POST recommended) plus a visible unsubscribe link, unsubscribes processed within 2 days, spam rate below 0.3%. Yahoo, *Sender Best Practices*, https://senders.yahooinc.com/best-practices
- yahoo.com publishes a DMARC policy of p=reject; gmail.com publishes p=none with sp=quarantine (DNS lookups of `_dmarc.yahoo.com` and `_dmarc.gmail.com` through https://dns.google/resolve, 2026-12-19). With either, an email tool cannot align a free address's From domain, which the bulk-sender rules require.
- CAN-SPAM: a valid physical postal address in every commercial email; opt-outs honored within 10 business days; no deceptive subject lines. Federal Trade Commission, *CAN-SPAM Act: A Compliance Guide for Business*, https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business
- Above the fold: in a 2018 eyetracking study, people spent about 57% of their page-viewing time above the fold and about 74% in the first two screenfuls. Nielsen Norman Group, *Scrolling and Attention*, https://www.nngroup.com/articles/scrolling-and-attention/
- Meta's personal-attributes policy: ads "must not contain content that asserts or implies personal attributes", including age; a passing reference to an age group or range is allowed, while "Meet other seniors" and "Are you 18 years old?" are given as examples that are not. Meta, *Advertising Standards: Privacy violations and personal attributes*, https://transparency.meta.com/policies/ad-standards/objectionable-content/privacy-violations-personal-attributes/
- Meta Special Ad Categories (housing, employment, credit and financial products, social issues, elections or politics) must be declared and limit targeting. Meta for Developers, *Special Ad Category*, https://developers.facebook.com/docs/marketing-api/audiences/special-ad-category
- Consumer endorsements: an ad that relates one or more consumers' experience is likely to be read as representing what consumers will generally achieve; without substantiation for that, the ad should clearly disclose the generally expected performance. 16 CFR 255.2(b), FTC Guides Concerning the Use of Endorsements and Testimonials in Advertising, https://www.law.cornell.edu/cfr/text/16/255.2
- Fake testimonials: a business may not write or create a consumer testimonial that misrepresents that the testimonialist exists, used the product, or had the experience described. 16 CFR 465.2, the FTC's Trade Regulation Rule on the Use of Consumer Reviews and Testimonials, in effect from October 21, 2024, https://www.law.cornell.edu/cfr/text/16/465.2
- Former and comparable prices: a former price must be the actual, bona fide price at which the article was openly offered for a reasonably substantial period; a "comparable value" claim must not exceed what representative sellers in the area charge. 16 CFR 233.1 and 233.2, FTC Guides Against Deceptive Pricing, https://www.law.cornell.edu/cfr/text/16/233.1 and https://www.law.cornell.edu/cfr/text/16/233.2
