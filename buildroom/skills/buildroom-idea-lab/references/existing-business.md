# Idea Lab: when the member already has a business

Someone who already has customers starts ahead. They can reach real people this week, and those people have already paid them for something. On this path every idea is a new product or service for the customers the business already has.

## 1. Start

`idea_lab.py new --name "..." --path existing` (add `--fast` for a quick pass). The founder block in `lab.json` gains five fields.

| Field | What goes in it | Where it comes from |
|---|---|---|
| `sells` | What the business sells today. | Business File §1, "What I do", and §3. |
| `serves` | Who it serves. | Business File §1, "Who I serve", and §2. |
| `customers` | Roughly how many past and current customers. A rough count is enough. | Ask, if the file does not say. |
| `customers_reachable` | A whole number: how many past and current customers they could contact this month. It starts empty, and the script asks for a number until one is given. 0 is a real answer. | Ask. |
| `asked_for` | What customers keep asking for that the business does not sell. | Ask. This is the best place to look for an idea. |

## 2. Read the Business File first, and do not re-ask

1. Follow `references/business-file-protocol.md`. Ask for the Business File before any question.
2. Read §1 (the business), §2 (the customer) and §3 (the offer). Fill `sells` and `serves` from them in the member's own words.
3. Say what you took: "From your Business File: you sell mobile bike repair to commuters. Is that still right?" One confirmation, not a new interview.
4. Ask only what the file does not answer. That is nearly always these three, one at a time:
   - "Roughly how many customers have you had, past and current?"
   - "How many of them could you contact this month?"
   - "What do customers keep asking you for that you do not sell?"
5. Then the two founder questions that still matter: what have you done for work (`experience`), and which problems have you watched your customers have, more than once (`problems_seen`). Skip either one if the file answers it.
6. If the member has no Business File, ask for all of it, and do not create a file here.

On this path `people_they_can_reach` is not required. The customers are the people.

These fields are facts about a real business. It may sell a warranty or state its own sales, so the script checks them only for blanks and dashes.

## 3. The ideas

1. Start from `asked_for` and from `problems_seen`. What customers already ask for is stronger than anything you can think up.
2. Each idea names the same customers, or one narrow group of them.
3. The labels are often stronger here: the founder has seen these customers for years. `observed` still needs what was seen in `sources`, such as "My own job notes" or "My customer list".
4. Everything else is the same: three to five ideas, the ten scores, research where you can search, the sensitivity setting, the choice.

Watch for one trap. A customer who buys one thing from the business will not always buy another. That is a `hypothesis` like any other, and the tests are how it gets checked.

## 4. Test one passes from the customers

On the new path the founder writes a list of names. Here, test one passes when `serves` is filled and `customers_reachable` is 5 or more. Do not ask for a separate list. The page says "Passed from your existing customers" with the number and who they are.

If `customers_reachable` is under 5 (0 included), the test does not pass this way. The member can still run it the usual way, with the `access` kit and a list of names.

Every other test runs as on the new path: the five conversations, the one-page promise, the result by hand, the price, and the first use without help. Existing customers are easier to reach, and politer. Remind the member that a kind word from a loyal customer is still not demand.

## 5. The page and the handoff

The page shows a box, "Your business today", with what the business sells, who it serves, how many customers and what they ask for. The handoff files carry who the business serves today beside the customer in the brief.
