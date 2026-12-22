# Files Cash Check can read

Open this when a file is not recognized, or to help the owner find the download. CSV and .xlsx both work. A PDF statement does not: ask for the CSV or Excel version from the same page.

**Finding the download.** On the bank's website, open the account's activity and look for Download or Export, then CSV or Excel. Ask for the last three months. Menus change: if the owner cannot see it, ask them to describe the page. Do not guess a menu.

| File | How sure | What the script does |
|---|---|---|
| Capital One card, Capital One 360 | Column names seen in a real or anonymized export | Reads it. The 360 file has no plus or minus: the direction comes from the type column |
| Square transactions | Column names seen in a real export | Groups money by the day Square sent it to the bank. Shows sales tax and tips collected. Leaves cash sales out |
| QuickBooks Online A/R and A/P aging, profit and loss | Column names seen in a real export | Aging gives totals owed. It has no due dates, so ask. Profit and loss shows costs that are missing from the bills |
| Chase, Bank of America, Wells Fargo | **Not confirmed on a real file** | Shows three masked lines and waits for the owner's yes |
| Any other bank or card | **Not confirmed** | Finds the header by name, checks the direction against the running balance, shows three masked lines and waits |

After a yes, the columns are remembered in `CashCheck/columns.json`, so next month there is no question.

**What the script settles by itself.** Title rows, totals and balance lines are left out and counted. A blank is not a zero. Two downloads that overlap are counted once; two real purchases for the same amount on the same day are both kept. Transfers between two accounts given together are removed. A credit card payment is a bill; the purchases on the card are not counted again.

**When it asks for your help**
- Wrong direction: `--flip "file name"`.
- A credit card file read as a bank file: `--card "file name"`.
- Columns it does not know: ask which is the date, the description and the amount, then `--columns "file name:date=0,desc=2,amount=3"` (counting from 0; use `out=` and `in=` for two money columns).
- A one-time purchase that should not repeat: `--one-time 2026-11-16:4850`.
- Exactly 1,000 lines, or another round number: the bank may have cut the file short. Check that the first date is the one they asked for.
- Square and a bank file together: the same money. The bank gives the sales, Square gives the tax and tips.

**Ask which card processor they use, and how long money takes to arrive,** when only a Square or other register file is given. Square Loans takes its payment from card sales before they reach the bank, so an advance there can look like weak sales: https://squareup.com/help/us/en/article/8546-repay-your-loan
