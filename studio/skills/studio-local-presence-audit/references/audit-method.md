# Local Presence Audit: the method

The audit answers five questions. A nearby customer settles the first four in a few minutes, usually on a phone; the fifth is what the owner lives with behind the counter:

| Area | The question |
|---|---|
| Found | Can a nearby customer find this business? |
| Trusted | Does what they find make them believe it? |
| Reachable | Can they act on it straight away? |
| Follow-up | Does the business stay in touch? |
| Runs well | Does it run without everything living in the owner's head? |

`scripts/audit.py catalog` lists every check with how it is made and what counts as a problem. This file is how to make them well.

## What counts as evidence

Each check is made one of four ways. The catalog says which.

- **Measured from the website** (`site`): `audit.py site URL --into AUDIT` records what it can support. It reads the home page once, from one place. Its speed figure is how long the server took to send that page; it is not a full speed test, so never call it a "page speed score".
- **Seen on a public page** (`look`): record the address and today's date. Write what you saw as a fact a stranger could confirm: "62 Google reviews; the newest is dated July 2026".
- **Asked of an AI tool** (`ask`): record the tool, the exact question and the date. An answer is one answer: the same question tomorrow may name different businesses. Say that; the page does.
- **Only the owner knows** (`owner`): missed calls, follow-up, repeat customers, the weekly numbers, the phone script, written processes and staff training. The source is "the owner". If the owner has not taken part, the check is `not_checked`. Never infer these from outside.

A check you could not make is `not_checked`. A page with eight honest checks is worth more than one with twenty-two guesses, and `audit.py check` refuses guesses.

## Writing what was seen

One or two sentences, in the `seen` field. Numbers with their comparison: "62 Google reviews. The three nearest bakeries have 418, 233 and 97." No adjectives doing the work of a number. No advice in this field: the catalog supplies the why, and the tool supplies the fix.

## The rivals

Up to five; the three nearest in the same category is the usual set. "Nearest" means the ones a customer in that town is shown beside this business, not national chains unless one is on the same street. For each: name, rating, review count, where and when you saw them. Then one line on their strength and one on this business's edge.

The edge must come from something you saw: opening hours, a service the rival does not list, what this business's reviews praise that the rival's do not. If you found none, leave it empty. A made-up edge is the fastest way to lose an owner who knows their street better than you do.

## AI answers

Ask the question a customer would ask, for example "best bakery in Mesa AZ for a birthday cake". Use the same question in each tool. Record at least three answers before scoring the check. The result is a count, "named in 1 of 3 answers", never a percentage of "visibility".

If you can search the web, your own answer is one of the tools: name yourself. The builder can paste the question into the other tools they use and tell you who was named.

## Permission

- **The builder's own business:** everything is open. Set `permission.owner_agreed` to true.
- **A client who has agreed:** the same, once the owner has answered the owner-only questions.
- **A prospect who does not know yet:** public pages only. Owner-only checks stay `not_checked`. The page will say how many checks were made.

In every case: do not call the business, send it a message, fill in its form, leave it a review, or sign in to anything. Reading a public page is the limit.

## After the checks

`audit.py check` until no `FIX` remains. The ranking is the catalog's, by weight. Do not reorder it to favor a problem an AI Momentum Studio tool happens to fix: the builder's standing with the owner rests on the list being right.
