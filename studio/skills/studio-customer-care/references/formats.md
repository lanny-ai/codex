# Which page or format, and when

For when words alone will not do it. Most replies need no page.

## Choose

| The moment | Use |
|---|---|
| "Where are you with my job?", or any job over a week | `status` |
| Something broke and we need to see it | `showme` |
| They can safely do it themselves | `steps` |
| A visit or call just ended with something agreed | `recap`, the same day |
| Handing over finished work | `help` |
| Angry, a loss, a serious mistake, or two rounds with no progress | `callsheet`, then the owner phones, then `recap` |
| They only need a fact | Just answer. No page |

If someone may be in danger now, the owner phones at once. No page first.

## Commands

```
care_pages.py fields KIND            the fields and a filled example
care_pages.py check FILE.json        fix every FIX, read every LOOK
care_pages.py build FILE.json OUT.html
```

Keep the JSON, photos and page in `CustomerCare/work/<id>/`. The Brand Kit is found by itself. Facts come only from the owner, the customer or an approved answer; leave out the rest. Look at the page at phone width before the owner sends it.

- **status:** keep the same file name and address, and replace the page at each stage. For a missed date, the new one goes in `date`, the old in `was`. After five days without an update the page says so itself. Agree who updates it first: a stale page is worse than none. No customer name, address, phone or price.
- **showme:** `subject` picks the drawings: `machine` or `surface`. For gas, fire, electric, water or heat set `danger` and ask the owner for the emergency line. Never guess it.
- **steps:** only jobs the owner says a customer can do safely.
- **recap:** may hold a price. Send it to that customer, never publish it.
- **help:** print at 100 percent and scan the paper first.
- **callsheet:** for the owner's eyes. Never send, publish or attach it.

## Photos

1. Ask first: "May I put a photo of your floor on your job page?" Then set `photo_permission` to true.
2. No faces, number plates, house numbers, mail, medicine or screens. Open every photo and look.
3. One real photo per stage, of that job. Never a stock or generated one.
4. The script takes out the hidden place and time.

## Where the page lives

- **Quickest:** send the file, or a screenshot of it, in the text or email. Right for `recap`.
- **A link:** a page on the builder's own site, or a GoHighLevel page made with the Lead Capture session. Right for `status`, `showme`, `steps` and where the `help` code points. Give a status page an address nobody could guess; take it down when the job closes.
- The owner sends it, with two plain lines: what it is, and what to do next.

## A 45 second video reply

Helps: explaining something they have to see, or a face for a new or worried customer. Hurts: anger or a loss (phone instead), bad news on price.

By a window, one take:

> "Hi Marcus, it's Dana. You asked why the new tile looks darker. [Show it.] This one is still wet from the grout. Watch: here is one that has dried since yesterday. Yours should match by Friday. If it doesn't, text me a photo and I'll come look. My number is under this video."

Under it, in writing: two lines on what it says, any date or price, the number. Captions on.

## A voice note

Helps: they sent one first, or a warm word is due. Hurts: prices or dates with no text, bad news, over 40 seconds, someone who hears poorly.

> "Hi Ana, Dana here. Got your message, and yes, we can move it. Luis comes Thursday at 8 instead of Wednesday. I'm typing the time below so you have it."

Then type it: "Thursday, January 7, 8 AM. Luis. Nothing for you to do."

Always the owner's real voice and face, never a cloned one.
