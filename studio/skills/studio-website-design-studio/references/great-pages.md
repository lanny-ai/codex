# Great pages: how to make one in a sitting

Read this before you design anything. It is the whole method for **"build me a website"**.

A page looks AI-made when nobody decided anything: a safe headline, a paragraph beside it, three boxes, a quote, a button. A page looks like a studio made it when it is **one thing, all the way down**. You are the studio.

## 1. Decide what the page IS

Finish this sentence before you touch the page: **"This page is a ______."** Not a style, an object or an event from their world.

- A roofer's page is the door of his truck. A bakery's is the window and today's list. A lawyer's is the front page of the paper. A physio's is the first appointment, minute by minute. A sleep teacher's is a paperback.

The object decides everything after that: the typeface (what would be painted, printed or stamped on it), the color (what color is the real one), the layout, even what the sections are called. If two ideas fit, take the odder one that is still true. Not every tradesman is a truck and not every coach is a paperback: look for what is particular to this one, a line a customer said, a habit, a thing they carry.

Then find **the one part only they could have**: their real price list, a day in the job, the map of the streets they serve, the number everyone calls, the thing on the wall. Build that part properly. It is what people will remember.

## 2. Start from a design, then make it theirs

`homepage.py designs` lists eight finished homepages. Pick by what the page could BE, not only by the trade. Read the whole file before you change it: the comments say why each part is built the way it is. Keep its craft: the size of the type, the pictures that run off the edge, the uneven columns, the space. Change everything else:

- **Every word.** Nothing of the sample's stays, not its jokes or its rhythm.
- **Every color.** Take them from something real: the photo, the truck, the uniform, the shop front, the old school library doors. One strong field, one ink, one accent at most. Not cream with a serif, not navy with gold, not pale gray-blue, not purple.
- **The typeface,** unless it is exactly right. Choose one with a voice. Never Inter, Roboto, Poppins, Montserrat, Playfair Display, Fraunces, Space Grotesk, Instrument Serif or DM Sans: half the internet wears them.
- **At least one part.** Take one out, and build one the sample does not have.

**They already have a logo, colors or typefaces** (from them, §22, or a Brand Kit): those are settled. Use them exactly as they are, whatever the lists above say, and let the idea, the layout, the sizes and the pictures make the page. If the gate objects to one, tell it why, once: `homepage.py look --chosen everywhere_font="their brand kit"`. Put an SVG logo in the page itself, so it keeps its own lettering.

Two builders with the same design should never recognize each other's page.

## 3. The craft

- **One thing on the first screen is enormous:** a photograph that fills it, a name that runs edge to edge, or a headline over 100px. Big means braver than feels polite. Timid is the most common failure.
- **Then quiet.** Two or three loud moments on a page, no more. If every part shouts, none does. Between them put small, plain, well-set things: a list, a caption, a price table, one paragraph.
- **A jump, not a ladder.** The largest type is at least five times the body text. Two sizes do most of the work.
- **No two neighbors alike.** Next to a full-width picture put a quiet list. Next to a field of color put white space. If three parts in a row are "heading left, words right", rebuild two.
- **Run something off the edge.** At least one picture or field of color touches both sides of the screen.
- **Lists are lists.** Set them like a menu, a price board, a timetable, a table of contents, with lines and real numbers. Never a row of matching boxes with icons.
- **Uneven on purpose.** Seven columns against four, a picture lower than its neighbor. Then line up every edge that should line up.
- **The ask is as big as the promise.** The phone number or address can be the largest thing on the page.
- **Text on a photo** sits on its dark, quiet part, with a soft shade behind it if it needs one.

## 4. Pictures

1. **Theirs, first and large.** Open every photo and look at it. Say to yourself what is really in it and never call it something it is not. Leave out one that is weak or that you cannot place, and tell them why. Crop hard. One great photo used huge beats five used small.
2. **Ask for three.** Each design carries notes on the pictures it wants (`data-shot`). Turn them into a list they can shoot on a phone in ten minutes: what, how close, which light. Offer it even when you go ahead without.
3. **No photos? Draw.** One subject from their world, made of five to twelve plain shapes in inline SVG, in two or three flat colors, filling half the first screen: a door, a kitchen phone, a row of roofs. Simple and bold, never a clip-art scene, never a blob. Or let huge type be the picture.
4. Never a stock photo passed off as theirs, never a generated person, never a gray box.

## 5. Words

You may write them here, from what the builder told you and nothing else. Keep `facts.md`: their answers in their own words. Every claim, number, name and promise on the page traces to a line in it. Leave out what you do not know.

- Write the way they talk. Say one true, particular thing where most sites say a general one. "Jo crawled under my porch in February" beats "exceptional service".
- The headline is a thing a person could say out loud, or simply the name, set huge.
- Cut anything a competitor could also say: quality, passion, solutions, tailored, trusted, elevate, seamless, journey, "we pride ourselves".
- A customer's words only with their yes, exactly as said.
- Nothing that goes stale: not "next month" or "two spots left". Name the month, or leave it out.
- Ask for one thing on the page, once at the top and once at the end.

## 6. Look, judge, fix. Twice

`homepage.py look` takes pictures of the page on a computer, a tablet and a phone. **Open every one.** You cannot judge a page from its code.

Be a friend with great taste who wants the builder to be proud of this. Find the five weakest things, worst first: too small, too even, crowded, empty, a photo cropped badly, a line anyone could have written, a phone screen that is only the desktop squeezed. Score eight things from 1 to 5: `stops`, `theirs`, `pictures`, `type`, `rhythm`, `words`, `phone`, `finish` (`homepage.py --help` says what each means and shows the file to write). Be honest: a 3 is a page you would scroll past. Fix, look again, judge again. Your own scores flatter you. If you can start a helper that has not seen the work (Claude Code and Codex can), do it for the last look: give it only the pictures and ask: "Studio or template? What gives it away?"

`homepage.py done` says SHOW IT or NOT YET. Show the builder nothing before SHOW IT, and never tell them about scores, looks or checks.
