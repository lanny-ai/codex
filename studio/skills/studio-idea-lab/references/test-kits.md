# Idea Lab: the six test kits

A kit is everything the builder needs in hand to run one test: the words to say, the things to do, and a sheet to write on. You prepare each kit for this customer and this idea, write it into `kits` in `lab.json`, and run `idea_lab.py kit IdeaLab/lab.json`. The script adds the fixed rules and the sheets, and writes one printable page for each prepared kit under `IdeaLab/kits/`.

Prepare the kit for the test the builder is on, not all six at once. An idea must be chosen first. `kit` refuses while any `FIX` line remains in the file, and `kit --test interviews` writes one kit only.

Each time `kit` writes a page, tell the builder the file name (for example `IdeaLab/kits/interviews.html`), which folder it is in, that a double-click opens it in a browser, and that it prints from the browser's Print. Then run `sheet` again, so the main page's next-step box links straight to it. The first time, call it "your sheet for this step"; after that, "kit" is fine. Every kit page starts with a box, "This test passes when:", which states the pass mark as a number ("At least 3 real customers finish the first task without your help."), and links back to the main page. If the builder cannot open files, paste the words of the kit into the chat. On a phone the sheets to write on are left out: the builder reads the questions there, types notes in their notes app, and pastes them to you.

The kits belong to the chosen idea, like everything else done for it. The chosen idea is changed with `switch`, or with a stop and `park`, never by hand: the kits then go with their idea and the next idea starts with none. If the choice is changed by hand anyway, `kit` refuses to print one idea's kits under another's name. A kit page on disk that the record no longer stands behind is replaced with a short notice that begins "Set aside on", and the command says which.

Every example below is made up, for a made-up founder who wants to help small dog grooming salons rebook their regulars. Write the builder's kit in the builder's words, for their customer. Do not copy these.

## The rule above all the others

The script checks kits by the shape of the words. It is a backstop. You are the first line: you do not write a leading question, a pitch, an invented testimonial, false scarcity, a promised result or a price where none belongs, in any wording, whether or not the script would catch it. When a `FIX` line is right, change what is being said. When it refuses honest words, reword plainly and tell the builder what you changed and why.

## 1. `access`: people you can reach

| Field | What goes in it |
|---|---|
| `places` | A list of where the founder knows these people: a club, a past job, a customer list. Required. |
| `note` | One line of your own to the builder. Optional. |

The page gives five ruled lines under each place for names. The bar is five people the founder can reach without paying for ads.

Example: `"places": ["The Saturday groomers' meetup", "Salons I trained people for", "The supplier's morning delivery round"]`

On the existing-business path this kit is usually not needed: test one passes from the customers the business already has.

## 2. `interviews`: five conversations about the problem

| Field | What goes in it |
|---|---|
| `outreach` | The short message that asks for the conversation. Required. |
| `questions` | 6 to 9 questions, written for this customer, about what already happened. |

The page adds the fixed "Never ask" list and five notes sheets, one for each conversation. Each sheet follows the questions on this builder's page: who and the date, then one box for each question, labeled with its number and its first words, then their exact words. So the builder writes the answer to question 4 in the box marked 4.

### The outreach message

It asks for a short talk about how they handle the problem today. It does not describe a product, name a price or sell.

Good:

> Hi Sam, it is Mara from the Saturday meetup. I am learning how small salons keep track of dogs that are due back. Could I ask you about the last time you did that? Fifteen minutes, and there is nothing to buy.

Bad, and why:

| Message | What is wrong |
|---|---|
| "Hi Sam, I have built a tool that sends rebooking notes for salons. Can I show you a quick demo?" | It describes the product and asks for a demo. That is a pitch. |
| "Hi Sam, I am launching a rebooking service at 29 a month. Early access is open, sign up this week." | It names a price and sells. |
| "Hi Sam, could I get your thoughts on my new app?" | It asks for an opinion about the idea, not about their week. |

### The questions

Ask about the last time it happened. People are kind about the future and accurate about the past.

Good:

1. Tell me about the last time a regular left without booking the next visit.
2. Could you walk me through what you did that day?
3. How did you find out the dog was overdue?
4. How many times did that come up last month?
5. What did it cost you the last time, in hours or in a lost slot?
6. What did you try before the way you do it now?

Bad, and why:

| Question | What is wrong |
|---|---|
| "Would you use a tool that sends rebooking notes?" | About the future. Everyone says yes. |
| "Do you think reminders are a good idea?" | Asks for an opinion. |
| "How much would you pay for this?" | A price nobody has to pay is a guess. Test 5, "Will they pay?", asks for real. |
| "If I built this, would you buy it?" | Hypothetical, and it pitches. |
| "Don't you find rebooking a pain?" | Leading. It hands them the answer. |
| "How likely are you to switch?" | A forecast of their own behavior. |

A polite request about the past is fine: "Could you walk me through last Monday?", "Can you tell me about the last time it happened?", "Would you show me how you did it last week?" The same opening about the future is not: "Could you see yourself using this?"

The fixed "Never ask" list on the page: "Would you use this?", "Do you think this is a good idea?", "How much would you pay?", "If we built this, would you buy it?", and anything about your idea before they have told you what happened.

When the builder comes back with notes, follow `references/notes-to-records.md`.

## 3. `demand`: do people want it? The promise page

| Field | What goes in it |
|---|---|
| `for_who` | Who the page is for, in words they would use for themselves. |
| `promise` | The one result the person gets. This is the headline. |
| `what_they_get` | A list, one item for each thing the person gets in the pilot. A list in `lab.json`, not one long string. |
| `cta_label` | The words on the one button. 60 letters at most. |
| `cta_target` | Where the button goes: one link or one email address. A link starts with `https://` in small letters (`http://` also works). **The builder supplies it.** |
| `pilot_note` | A plain note on what the pilot means for the person. It must use the word "pilot". The page prints the heading "This is a pilot" above it, so do not start the note with those words: the script prints a line to look at if you do. |
| `from` | One line on who is offering this: a name, a business name, a town. Optional. It gets the same word checks as the rest of the page, so no phone number, address or link. |
| `size_confirmed` | Not printed. When the page states the size of the pilot ("I can take three salons"), the script asks you to confirm it with the builder. Write their answer here ("yes"), and the line to look at goes away. |

`kit` writes two files. `IdeaLab/kits/demand.html` is for the builder: how to share the page, the page's words as plain text to paste, how to count, a count sheet (where it was shown, date, shown to, acted, what counted as acting) and five numbered rows for who they showed it to. `IdeaLab/promise/index.html` is the page itself, for other people. The promise page wears the builder's own Brand Kit when the Design Director has locked one, and is plain when there is none or when the record is prepared for a client.

### The rules of the page

1. **One call to action.** One button, one target. No second link, no phone number, no "or email me", no social handle, no "book a call" anywhere in the text, and no second thing to do in the words on the button itself: "Email Priya or call the front desk" is two. The button is one action, so its words carry no "or", "and", "then", "plus", slash, ampersand, bracket, comma or second sentence that brings in another one ("Yes, I want to try it" is one action and is fine). The text names no other way to answer either: not a phone, a voicemail, a code to scan, a visit to the shop, a waiting list at the till.
2. **The builder supplies the target.** Ask: "Where should people go to say yes? A link of yours or your email address." Never invent an address. An email address becomes a button that opens an email to it, with the headline as the subject. The page also prints the target as plain text under the button, so someone holding a printout, or with no mail app, can still answer. That printed target is the same one thing to do, not a second one. Tell the builder to try the button before showing the page to anyone.
3. **A pilot note.** It says plainly that this is a pilot: done by hand, small, and what the person can expect.
4. **No testimonials and no customer counts.** A pilot has none yet. No quote from a customer, no praise handed to a named person or business with or without quote marks ("Tom says it is the best report he has seen", "Dana at Paws loves it", "Dana Smith: so easy"), none handed to a crowd ("groomers everywhere are talking about it", "the owners I work with love it"), no star rating, no "trusted by", no "used by", no logos, no "as seen in".
5. **No scarcity and no time pressure.** No "only 3 spots left", no "offer ends Friday", no deadline for answering ("reply by Friday to get in"). A true size for the pilot is fine ("I can take three salons"). The script asks you to confirm it with the builder. Ask them, then write their answer in `size_confirmed`. Words of hurry are refused whatever they are tied to: "this week only", "time is running out", "decide today", "before the price goes up", "48 hours to reply", "before the list fills".
6. **No promise of money or results.** No amount of money, no percentage, no share ("a third of the time", "half the cost"), no "double", no "more bookings", no "never again", no hours saved with a number. Say what the person gets, not what it will earn them. The price is not on this page. It belongs in test 5, "Will they pay?".
7. **Nothing collected, nothing loaded.** The page is one file. It has no form, no tracking and nothing from other sites. The counting is the builder's, by hand.
8. **The builder shares it, and only it.** The kit page gives two ways anyone can do. One: open the page, choose Print, and either print it or save it as a PDF, then hand over the paper or send the PDF. Two: paste the plain-text version from the kit page into an email or a message. It has the same words and the same one thing to do, and nothing added. Say to the builder: share only that one page. The rest of the IdeaLab folder holds your notes and other people's words: never upload or send the folder. If they want it online as a web page, offer the Lead Capture session. You publish nothing and send nothing.

Good:

| Field | Example |
|---|---|
| `for_who` | For owners of small dog grooming salons |
| `promise` | A rebooking note for every dog that is due, written for you each Monday |
| `what_they_get` | ["A list each Monday of the dogs that are due back", "A short note for each owner, in your words, ready for you to send", "A Friday summary of who replied"] |
| `cta_label` | Email me to take part |
| `cta_target` | (the builder's own email address) |
| `pilot_note` | This pilot runs for four weeks. I do the work by hand for three salons. There is no charge, you send every note yourself, and you can stop at any time. |

Bad, and why:

| Text | What is wrong |
|---|---|
| "Fill every empty slot and double your bookings" | A promised result. Nobody can know that. |
| "Save 5 hours a week" | A result with a number. Say what they get: "A note for each owner, ready to send". |
| "This saved my salon." Jo, salon owner | An invented testimonial. There are no customers yet. |
| "Trusted by 40 salons" | An invented customer count. |
| "Only 3 spots left, offer ends Friday" | False scarcity and time pressure. |
| "Or call me on 555 010 0199" | A second thing to do. |
| "It costs $29 a month" | A price on the promise page. |

One result of the founder's own may be stated, in their own voice, once the delivered test is recorded as done: "I have done this by hand for three salons", for no more people than the record shows good results for.

## 4. `delivered`: do it by hand for three people

| Field | What goes in it |
|---|---|
| `steps` | A list of what the founder does by hand, in order. Required. |
| `good_looks_like` | What a good result looks like, in one or two sentences. |

The page shows the steps as a tick list and three record sheets, one for each customer: customer, hours it took, was the result good, what went wrong.

Example steps: "Ask the salon for the list of dogs and their last visit", "Mark every dog that is past its usual gap", "Write one short note for each owner", "Give the notes to the salon owner on Monday morning", "On Friday, ask who replied and who booked".

No product yet. The point is to learn what the work really takes before any of it is built.

## 5. `price`: will they pay?

| Field | What goes in it |
|---|---|
| `price` | The one specific price. The price and nothing else. |
| `say` | The words that name the price. |
| `after` | What to do after naming it. |
| `commitment` | What counts as a yes: a deposit, a signed order, a booked start date. |

The page adds the fixed rules: name the price once, in plain words. Then stop talking. A no is a result: write it down and thank them. Nobody is charged without their clear agreement and clear terms. It ends with five numbered rows for who the price was named to (name, date, yes, no or what they said) and a tally: asked, said yes.

**The test passes only on a yes.** The box at the top of the page says so: at least 1 real customer says yes to the price you named. If nobody does, the test did not pass, and the builder writes down the count ("0 of 4 said yes"). That is a result too: lower the price, change the promise, or stop.

Good: `say`: "It is $29 a month for one salon." `after`: "Say nothing more until they answer. If they say no, thank them and write it down." `commitment`: "A yes in writing with the date they want to start. Saying they like it does not count."

Bad, and why:

| Words | What is wrong |
|---|---|
| "It is $29 a month, but the price goes up on Friday." | Pressure. |
| "What would it take to get you started today?" | Pressure. A no is a result. |
| "Everyone else has said yes." | Pressure, and not true. |

"You can decide now or next week" is fine. It takes pressure off.

## 6. `prototype`: can they use it without help?

| Field | What goes in it |
|---|---|
| `task` | The one first task the customer tries alone. Required. |
| `say_before` | What the founder says before they start. |
| `watch_for` | A list of things to watch for. Optional. |

The page adds the fixed watch rules: give the task and nothing else. Do not explain, point or help. Write down where they stop. Thank them. Then three record sheets: customer, finished without help, minutes, where they got stuck.

Example: `task`: "Open this week's list and send the first note." `say_before`: "I am going to stay quiet while you try this. There is no wrong way to do it."

## What the checker refuses, in one place

- **Any kit:** a promise of money or a sure result, a forecast, a claim that the idea is legal or within the rules, a blank or a placeholder, an em or en dash, a field name it does not know, text over 2,000 letters, a list over 30 items, kits with no idea chosen.
- **`access`:** no places.
- **`interviews`:** no outreach message; fewer than 6 or more than 9 questions; a question that is leading, hypothetical or about the future; the same question twice; a question too short to be one; an outreach message that pitches, sells, describes the product or names a price or a discount.
- **`demand`:** an empty required field; a pilot note that does not say it is a pilot; a target that is not one link or one email address; more than one call to action, in the text or in the words on the button; a testimonial, praise from a named person or a customer count; false scarcity or a deadline for answering; a promise of money or a result; any amount of money, percentage or share of improvement; a result of the founder's own that the record does not hold.
- **`delivered`:** no steps.
- **`price`:** no price, no words that name it, nothing that counts as a commitment; a script that pressures; anything promised beside the price.
- **`prototype`:** no task.

It prints a line to look at for a stated pilot size (confirm it with the builder), for a pilot note that starts with the words of its own heading, and for price words that do not seem to name the price.

A kit can pass every one of these and still be dishonest. The list is what the script can see. The rule is yours to keep.
