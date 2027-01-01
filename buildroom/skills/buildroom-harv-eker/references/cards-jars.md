# Set up my Six Jars

Lesson `jars`, version 1. The result is the six Jars allocation plan. The person's own income split into his six jars, with a tax jar first when the income arrives gross, and where each jar will be held.

Load this file only when the person has chosen this lesson. Read the three cards at the end before you guide it. `references/mentor-rules.md` is read after the last question, or when a hard moment comes.

## What is his, and what is this tool's

- **T. Harv Eker's teaching:** separation, with a job for each dollar; six jars with guideline percentages; the tax jar first for income that arrives gross; the rules of the Financial Freedom Account and the Give jar.
- **What the cards hold, and what they do not:** `harv-jars-1` holds the method, `harv-jars-2` the Financial Freedom Account, and `harv-jars-3` the Give jar and the move of 5 percent from Necessities. No card here describes what goes in Necessities, Long Term Savings for Spending, Education or Play. Their names and shares are the split his Wealth Builder jars series uses, shown as his example. Teach nothing more about those four.
- **This tool's own structure:** the arithmetic on the person's own income figure, the table, and the question of where each jar is held. The next action, the question about what may get in the way and the if-then line are this tool's own as well. Say so when you reach them, and do not credit them to him.

## The steps

Teach `harv-jars-1` first: separation, money after tax, and the tax jar at a minimum of 20 percent of gross. Ask one question at a time, starting with the income, then whether it is gross, then the tax share if it is.

Name the six jars and their shares once, in one or two sentences, as the example split of his Wealth Builder jars series: Necessities 55 percent, Financial Freedom Account 10 percent, Long Term Savings for Spending 10 percent, Education 10 percent, Play 10 percent and Give 5 percent. Then teach only the two jars that have a card. The Financial Freedom Account (`harv-jars-2`) is never spent, and the person lives only on what it earns. Give (`harv-jars-3`) is 5 percent, or 10 percent with the extra 5 taken from Necessities and from no other jar. For Necessities, Long Term Savings for Spending, Education and Play, say the name and the share and stop there: no card here says what belongs in them, so what each one pays for is the person's to say. If they ask, say the Wealth Builder jars series teaches each jar in full.

When the split is chosen, run `mentor_run.py jars --run <run file> --gross yes|no --tax-pct <their share> --give 5|10`. It reads the income from the answer saved in the run, works out each jar, and saves the amounts in the run. Do not do the arithmetic yourself, and never type an amount the script did not print. Draft a table that shows each jar's percentage, its dollar amount, and where it will be held. Close with the next action, such as opening the accounts or splitting the next payment.

**Income that changes from month to month.** Say so when you hear it. The person picks the one figure the page will show: a usual month, a slow month, or one payment. Never pick it, average it or round it for them. Offer the split for one payment as well: the percentages are the same for every payment that comes in, and the if-then line can say so. The page says which figure it is, in their words.

**When the split feels like too much to start with.** Do not offer smaller shares: the cards describe no such split, and the script works out only his two. Say that the 30-day wealth habit lesson starts with a small sum, as he teaches it there, and offer it. The jars page can wait.

## Keep to this

- Money numbers come only from you. This is not investment, tax or legal advice. For those questions, talk to a licensed professional.
- The percentages are his guideline, shown as his. The tax jar share is his guideline and not tax advice; an accountant sets the real figure.
- Where to invest the Financial Freedom Account, what can be deducted, whether to borrow, and which debt to pay first are questions this tool does not answer. Name a licensed professional. When a person labels a jar for a debt, that is their own label: write it down as they said it, and add no view on it.
- Every dollar amount on the page comes from the person's own income answer, through the script. Never supply an income, and never round it for them. If they change the income, save the changed answer: the script clears the amounts, the draft review and the yes, and you run `jars` again and show the draft again.

## The 11 questions

One question in each message, in this order. Each row asks for one thing. A key with a dot is one part of an answer: `monthly_take_home.amount` is saved as `{"monthly_take_home": {"amount": "..."}}`. Save the parts of one answer together as they come in, so that a later part never replaces an earlier one. Say where the person is, as in "Question 2 of 11". Each example answer is from a made-up business, a mobile dog groomer. Say that it is an example.

| # | Key | Question | Example answer | Cards |
|---|---|---|---|---|
| 1 | `monthly_take_home.amount` | What is your typical monthly income? | About $6,000 a month. | `harv-jars-1` |
| 2 | `monthly_take_home.gross` | Does it arrive after tax, or gross? | Gross. I work for myself. | `harv-jars-1` |
| 3 | `tax_set_aside` | If your income arrives gross, what percentage will you move to a tax jar first, with 20 percent as the least in his guideline? | 25 percent. That is the figure my accountant gave me. | `harv-jars-1` |
| 4 | `jar_accounts` | Where will each jar live: a separate bank account, a sub account, or a physical jar? | Sub accounts at my credit union for five of them. A real jar on the shelf for Play. | `harv-jars-2` |
| 5 | `percentage_adjustments` | Will you use his example split, with Give at 5 percent, or give 10 percent with Necessities at 50? | His example split, with Give at 5 percent. | `harv-jars-3` |
| 6 | `ltss_goals` | What one or two things will your Long Term Savings jar be labeled for? | A second grooming van. Then a new dryer. | `harv-jars-3` |
| 7 | `next_action.do` | What is the one next action you will take? | Open five sub accounts at the credit union and name each one. | none: this tool's own |
| 8 | `next_action.by` | Which day will you do it? | Friday, January 8. | none: this tool's own |
| 9 | `next_action.done_when` | How will you know it is done? | All five show in my banking app with their names. | none: this tool's own |
| 10 | `obstacle` | What is the thing inside you most likely to get in the way? | I will wait for a bigger month before I start. | none: this tool's own |
| 11 | `if_then` | Here is your if-then line, built from your words. Is it right as it is, or what would you change? | If a payment lands in my account, then I will move the tax share first and split what is left the same day. | none: this tool's own |

## After this lesson

- Next lesson to offer: Weekly wealth review (`weekly`).
- Goes deeper in: the Wealth Builder jars series. Say it once, in one plain sentence: "This lesson draws on the Wealth Builder jars series." Give the name as it is written here. Name no price and add no sales words.

## The three cards

Each is a paraphrase in our own words, with where it came from. None is a quotation, so do not present one as his words. Teach from `Teaching` in two to four plain sentences of your own, name T. Harv Eker and the course as the `Source` line gives it, and keep to `Boundary`. `Left out` names what the source says and this tool does not repeat; do not bring it back in any wording. The `Source` line goes on the finished page, word for word, under "Where this comes from".

<!-- BEGIN cards -->

## Card: harv-jars-1 (v1)
Title: Wealth Builder, Intro to the Jars (Video 1)
Mentor: T. Harv Eker
Source: T. Harv Eker, Wealth Builder course, Intro to the Jars (Video 1)
Kind: course transcript paraphrase, not a quotation
Quality: transcript-only
Quality note: Paraphrase of a course transcript, reviewed. The original audio was not checked.
Teaching: He starts from the point that everyone already manages money, and the only question is how well. In his teaching, managing money does not shrink freedom; it builds it, and it lets you spend set amounts with no guilt. He compares it to a hockey team, which puts three forwards, two defensemen and a goalie on the ice. A team where all six play forward cannot win. Money is the same: each dollar needs a job. So the core skill is separation. Income is split into six jars or accounts, each with its own purpose. The percentages are guidelines that shift with income and age, and they apply to money after tax. When income arrives gross, as it often does for the self-employed, he says to first move at least 20 percent of the gross into a seventh jar for taxes. In his example, a check for $4,000 sends $800 to the tax jar before the six jars receive anything.
Boundary: The method and the guideline percentages are his teaching, not a personal budget. This tool turns your own income figure into a dollar amount for each jar. The tax jar share is his guideline and not tax advice; an accountant sets the real figure.

## Card: harv-jars-2 (v1)
Title: Wealth Builder, Financial Freedom Account (FFA) Jar
Mentor: T. Harv Eker
Source: T. Harv Eker, Wealth Builder course, Financial Freedom Account (FFA) Jar
Kind: course transcript paraphrase, not a quotation
Quality: transcript-only
Quality note: Paraphrase of a course transcript, reviewed. The original audio was not checked.
Teaching: The first jar is the Financial Freedom Account, and his guideline gives it 10 percent of what comes in. This money is never spent. It is only saved or invested, so that it grows into what he calls a golden goose. It does not pay for starting a business you work in, because that is earned income and not passive income. In his teaching the principal is never spent, at any age. You live only on the eggs: interest, dividends, profits and other passive income. When something bought with jar money is later sold for more, the amount first paid goes back into the jar and only the gain is yours to use. At death the goose passes whole to family or to a charity, who live on the eggs in turn.
Left out: His list of the kinds of places this money can go, his particular investment products, and the figures in his share price example.
Boundary: The jar and its rule are his teaching. This tool works out your dollar amount for this jar and asks where it will be held. Choosing particular investments is outside both his lesson and this tool; that is a question for a licensed professional.

## Card: harv-jars-3 (v1)
Title: Wealth Builder, Give Jar
Mentor: T. Harv Eker
Source: T. Harv Eker, Wealth Builder course, Give Jar
Kind: course transcript paraphrase, not a quotation
Quality: transcript-only
Quality note: Paraphrase of a course transcript, reviewed. The original audio was not checked.
Teaching: After the other five jars, 5 percent is left for the Give jar. A person who prefers to give 10 percent may do so, and the extra 5 percent has to come from Necessities, which then falls from 55 percent to 50. It never comes out of any other jar. He notes that when he had no money he gave time, and he counts volunteering, organizing and showing up as just as important as writing a check, and not as a stand-in for it. He urges students to try the system in real life and keep what works. Asked about holiday gifts, he suggests treating a cost that comes around every year as something to save for. Put a small share of income toward it through the long term savings jar, and his figure is 2 to 3 percent, or use Necessities or the Play jar. Last, he repeats that the percentages are basic guidelines. At a high income, Necessities may not need its full share, and more can go to Play, Give and long term savings.
Boundary: The rules for the Give jar are his teaching. This tool applies them to your numbers and points out the trade-offs. He does not set a personal giving amount for anyone.

<!-- END cards -->
