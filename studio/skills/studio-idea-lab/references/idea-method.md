# Idea Lab: finding and choosing

## 1. The founder comes first

Ask one question at a time and write the answers in the builder's words. These seven are the whole list, the same seven as in the session instructions, and each has its place in the record. There are no other questions before the first page.

| Ask | Field in `founder` | Why |
|---|---|---|
| What have you done for work? | `experience` | Ideas are matched to experience. |
| What are you good at? | `strengths` | An idea should lean on a strength. |
| Which problems have you watched happen, more than once, with your own eyes? | `problems_seen` | A problem seen first-hand beats a problem read about. |
| Who could you talk to this month without paying for ads? | `people_they_can_reach` | With nobody to ask, nothing can be tested. Write who, and about how many: the script asks for a number. |
| What do you want to stay away from? | `constraints` | An idea that needs what the founder will not do is the wrong idea. |
| How many hours a week can you put into testing? | `hours_per_week` | The tests must fit the life. |
| How much money can you put into testing? | `budget` | The tests must fit the budget. |

Each question asks one thing. Tell the builder once: the more detail you give, the better the ideas fit you. After the fourth, say "three more, then your first page". If the builder has a Studio File, read it first and skip what it answers. The page shows these answers back to the builder under "You", in their words.

**A builder who already has a business** (`new --path existing`) is asked different questions: what they sell, who they serve, roughly how many past and current customers, how many of those they could contact this month, and what customers keep asking for that they do not sell. Read the Studio File first and ask only what it does not answer. See `references/existing-business.md`.

**In fast mode** (`new --fast`) ask three questions only: what have you done for work, which problems have you watched happen more than once, and who could you talk to this month without paying for ads. The rest waits for the full run. See `references/fast-mode.md`.

## 2. From answers to ideas

Start from a problem the founder has seen, for people the founder can reach. Then ask what a small product or service would do about it. Write three to five. Each one needs:

- **Who it is for**: one kind of person, narrow enough to find. "Office managers at small dental practices", not "small businesses".
- **The job that hurts**: what they are trying to get done, and what goes wrong.
- **What they do about it today**: every real problem has a workaround. No workaround often means no real problem.
- **Why they would come back**: weekly, monthly, or once.
- **How you would reach them**: a place they already gather where the founder is welcome.
- **What AI adds**: what the customer gets that they could not get without it. "It uses AI" is not an answer. If nothing, the idea may still be good, but AI is not its point.
- **The founder's edge**: experience, trust, or information others lack.
- **What could go wrong**: privacy, safety, the rules of a site or app it depends on, a wrong answer that costs someone money.
- **The cheapest test**: usually doing it by hand for one customer. A plan may name how many people and by when ("Show the page to ten owners by March 1"). It may not say what they will do or what it will earn.

Do not assume the idea is an app, sold to consumers, free to start, or a subscription. Those are choices to test, not defaults.

**No result numbers.** An idea says what the customer gets, in words. It does not say "saves 10 hours a week", "cuts the cost in half" or "brings in $5,000 a month": a result number is a guess until a test shows it, and the script refuses one in an idea, in the reason for the choice, in the reason for the call and in the brief. A sum the customer pays today ("they pay about $200 a month for software") is a plain fact and passes. A number to measure belongs in the stopping point and in the tests for the first version.

**The first page.** As soon as three ideas are written, with every field filled, each claim labeled and the sensitivity setting made (section 7), run `idea_lab.py sheet IdeaLab/lab.json`. It makes a first page before anything is scored: each idea says "Not scored yet" and there are no totals. Give the builder the short summary from `idea_lab.py text IdeaLab/lab.json` in the chat, then tell them how to open `IdeaLab/Idea_Lab.html`, which opens in a browser: which folder it is in, that a double-click opens it, and how to print it. Seeing the ideas side by side early is worth more than waiting for the scores.

## 3. Eleven patterns to check an idea against

These come from looking at what lean, AI-using businesses that grew had in common. They are rules of thumb, not laws: a business can have all eleven and fail. Use them as questions.

1. **Problem and answer fit.** Is there a pain the customer already recognizes?
2. **Money that repeats.** Is there a reason to pay more than once?
3. **Spreads by use.** Does using it naturally show it to someone else? Being shared is not the same as getting more valuable with each user; do not confuse the two.
4. **AI that earns its place.** Does AI make the result clearly better, faster or cheaper for the customer?
5. **Close to the customer.** Can the founder talk to users every week and change the product because of it?
6. **Lean.** Can it be run by one person, with customers found without paid ads at first?
7. **Quick to change.** Can the founder change direction in a week when the evidence says so?
8. **Fits where they already work.** Does it sit inside a tool or routine the customer already uses?
9. **One niche first.** Can it win one small group before it tries for more?
10. **Easy to pay for.** Is the price clear and the benefit something they can measure, like time saved?
11. **Simple.** Could a non-technical person use it without instructions?

## 4. Marking how well a thing is known

| Label in the record | What you say, and what the page shows | Meaning |
|---|---|---|
| `observed` | Seen it myself | The founder saw it, or holds the record. |
| `reported` | Someone told me | A named person said it. Not checked. |
| `inferred` | Worked out | Reasoned from what was seen or said. |
| `hypothesis` | A guess so far | A guess, not yet tested. |
| `unknown` | Not known yet | Nobody knows. |

The record keeps the short names. When you speak to the builder, use the plain words. The page shows where each "seen" or "told" label comes from right under it ("seen: her own practice"), so write the source the way the builder would say it.

`observed` and `reported` need a source written down: what was seen or who said it, in `sources`, or a research row for that claim. `basis` and `sources` are both keyed by the claim's name: `customer`, `painful_job`, `current_alternative`, `recurring_value`, `how_to_reach`. For example `"basis": {"customer": "observed"}` and `"sources": {"customer": "Her own practice"}`. A source names a person, a page or a record. "The internet", "from memory", "an AI said", "I just know", "trust me", "my experience", "obviously", "everybody says", "my gut" and "lots of people" are not sources, and neither is an opinion ("everybody says they would love it"). Ask who one person was and what they did. A label only goes up when the test result or the record is kept. Most claims start as `hypothesis`. That is the honest starting point, not a weakness.

**Research.** Before scoring, look for who already sells something similar, what it costs and where these customers complain, and record only what you found, with its source and the day you found it. A research row can raise a claim to `reported`, never to `observed`. If you cannot search the web, set `web_search` to `"no"`, tell the builder, and leave every label as it is. The steps are in `references/research-method.md`.

## 5. Ten questions, 0 to 2 each

`idea_lab.py catalog` prints them, each with its `id` and what 0, 1 and 2 mean. An idea's `scores` is keyed by those ids (`customer_access`, `pain`, `current_spend`, `recurring_value`, `first_use_value`, `narrow_scope`, `advantage`, `distribution`, `margin`, `safety`): take them from `catalog`, not from memory. The questions: can you reach them, does it hurt often, do they already pay or work around it, would they come back, does it help the first time, is it one small thing, do you have an edge, do you have a way to be seen, could the sums work, is it safe to offer.

The total compares these ideas with each other. It forecasts nothing. A high total made of guesses is still guesses, and the checker says so.

## 6. Choosing

The builder chooses. If they pick an idea that is not the top score, that is allowed; they write down why. Before any test they also write:

- the one belief that sinks the idea if it is wrong (the page calls it "What would have to be true"),
- the smallest test that could prove it wrong,
- the result that would make them stop or change course. It needs a number or a date ("fewer than 2 of 5 say yes within two weeks", "nobody has replied by March"): a line drawn is not a forecast, and a line with no number can never be reached. The script prints a line to look at when there is neither.

Deciding the stopping point before the test is what keeps a hopeful founder honest afterward. An idea that scores 0 on reaching the customer cannot be chosen: none of the tests can run.

## 7. The sensitivity setting

Every idea carries `sensitive`: a list with any of `health`, `money`, `legal`, `children`, or `["none"]`. It answers: if this gave someone a wrong answer, could it hurt their health, cost them money, read as legal advice, or involve children?

**You set it, from the idea itself.** It is not a question for the builder. A plan for a kitchen remodel touches money. A reminder to dental patients touches health. A take-home shampoo kit touches none. Only when you are unsure, ask one plain question about the one thing you are unsure of: "Could a wrong answer here cost someone money?" Never ask all four at once.

| Setting | The note the page shows |
|---|---|
| `health` | Because this touches people's health, have a health professional check the first few things it tells people. That is all. |
| `money` | Because this touches people's money, have someone who does this for a living check your first few plans. That is all. |
| `legal` | Because this can read as legal advice, have a lawyer read the first few things it tells people. This page is not legal advice. |
| `children` | Because this involves children, ask a parent or guardian to agree first, and keep as little about a child as you can. |

The note says what to do, not who to hire, and the page shows each one once, with the names of the ideas it is about. If the builder is worried by it, say: "This does not mean you cannot do it. Often the person who checks is you."

For a sensitive idea, `risks` must say who could be hurt if an answer is wrong and who checks it. A sensitive idea is not a bad idea. It is one where a named person has to check the work. You never say an idea is legal, safe or allowed: nobody in the session can know that. You name the risk and say who must check.

## 8. The parking lot

An idea the builder likes but will not test now is parked, not deleted.

- `idea_lab.py park IdeaLab/lab.json "Idea name" --reason "..."` moves it off the compared list, with the reason and the date. The page shows it under "Parking lot".
- `idea_lab.py unpark IdeaLab/lab.json "Idea name"` brings it back.
- Before a choice is made, three ideas must stay on the list. Add one first if parking would leave two.
- The chosen idea cannot be parked while it is still being tested. If the builder makes the call to stop it, it can be parked. Its tests, its call, its test kits and its brief are kept with it, the board is cleared, and the builder chooses another idea from the list. Its kit pages and promise page on disk are replaced with a short notice that begins "Set aside on", and its handoff files are withdrawn, so nothing of the old idea is left looking current. The command prints each file it replaced: tell the builder.
- Bringing it back with `unpark` restores that record when the board is clean. If another idea is chosen by then, the record stays with the idea under `earlier_record` and comes back when you `switch` to it. Run `kit` again to make its pages again.
- **Switching.** Everything done for an idea belongs to that idea. Each idea has a permanent `id` given by the script, and the record's `work_for` holds the id of the idea the work on the board belongs to. Never type either, and never change the chosen idea by hand. To work on another idea without stopping this one: `idea_lab.py switch IdeaLab/lab.json "Idea name" --reason "..."`. The idea chosen until now keeps its tests, its call, its kits and its brief under `earlier_record`, its pages are set aside and its handoff files withdrawn, and the named idea gets a clean board, or its own earlier work back. `switch` needs the reason, and an idea in the parking lot is brought back with `unpark` first. If the choice is changed by hand anyway, `check` prints one line to fix, and `sheet`, `kit`, `ready` and `handoff` refuse until `switch` is run. Renaming an idea changes nothing.
- No more than five ideas are compared at once, so park one before bringing a sixth back.

Use it when a builder cannot let go of an idea ("we will park it, with your reason, and it will be on the page"), and after a stop.

## 9. The cost check

For an idea with a cost each time it is used, which most AI products have. It goes in the chosen idea's `cost`, and every number is the builder's own.

| Field | The question to ask |
|---|---|
| `per_use` | What does one use cost you, the AI and anything else? |
| `uses_per_month` | How many times would one customer use it in a month? |
| `other_per_month` | What else does one customer cost you each month? |
| `price_per_month` | What price per customer per month are you thinking of? |
| `currency` | Optional: the sign or word to show beside the figures. |
| `your_hours_per_customer_per_month` | Optional: about how many hours of your own time does one customer take in a month? Ask it when the builder does the work by hand. |

The script works out what is left for one customer for one month, and what share of the price that is. The page shows it as "Sums from your own numbers". It prints a `LOOK` line when nothing is left, or when less than 30 percent of the price is left. Then one of the price, the number of uses or the cost of one use has to change, and that is worth knowing before anything is built.

The sums leave out the builder's own time, and the page says so ("before your own time") until the hours are given. Then it shows the hours beside what is left. When the idea is delivered by hand and the hours are missing, the script prints a line to look at. The hours are never turned into money: no hourly rate and no income figure.

What it never does, and you never do: multiply by a number of customers, show revenue, or guess a number the builder does not have. If the builder does not know a figure, help them look it up, or leave the block out. Fill all four numbers or none.

## 10. What the checker refuses

Fewer than three or more than five ideas. An empty field. Hidden letters in any text. A "seen" or "told" claim with no source and no research row. A source that does not say who or what page, or that is only an opinion. An answer to "who can you reach" with no number in it. A score that is not 0, 1 or 2. An AI reason that only says it uses AI. Any promise of money, an exit or a sure result. Any forecast of money or customers, and any figure for how big a market is. A result stated as a number in an idea, in the reason for the choice, in the reason for the call or in the brief: money as a gain, a share or a multiple beside a word of improvement, hours saved. A claim that the idea is legal or within the rules. A sensitivity setting that is missing, or a sensitive idea whose risks do not say what could go wrong. A cost number that is not a number. A blank, a placeholder, or an em or en dash. A chosen idea with no reason, no sinking belief, no test or no stopping point. Work on the board that belongs to another idea than the one chosen. A later test marked done before an earlier one. A demand test that does not say what counted as acting. A charge nobody agreed to. A call to continue without the evidence. The refusals for research rows, notes and kits are listed in their own reference files.

In fast mode, the founder's picture, the research, the sinking belief, the stopping point and the sensitivity setting become lines to look at that end "(skipped in the quick pass)", not lines to fix. Nothing else is relaxed.

Before a choice is made, scores that are not given yet are listed as lines to fix but do not stop the first page. A stopping point and the brief's pass marks may name a count and a time.

The checker is a backstop. It works by pattern and it misses things. You are the first line: do not write what it would refuse, in any wording, and do not reword a refused sentence only to get it through. When it does refuse something, never read its line to the builder word for word: say what needs doing kindly, in your own words.
