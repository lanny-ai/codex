# The plan file: CashCheck/cash.json

Open this only when a field is unclear. Money is in dollars. `null` means "not known", never zero. The scripts read this file; you write the owner's answers into it.

| Field | What goes in it |
|---|---|
| `start.date`, `start.balance` | The day the forecast begins, and what was in the bank at the start of that day, all business accounts together. After `read` it is the day after the last line in the file |
| `start.not_cleared` | Checks and payments already sent that have not left the bank |
| `set_aside.sales_tax`, `.payroll_tax`, `.tips` | Money held for others today. It is taken off "cash you can use" |
| `late.payroll_tax`, `late.sales_tax` | true or false, from the owner. true on either stops the forecast |
| `payroll` | "yes" or "none" |
| `payroll_tax_in_payroll` | true when the payroll amount already includes the payroll taxes |
| `sales.weekly` | What reaches the bank in an average week, after card fees |
| `sales.cash_banked_weekly` | Cash the owner deposits each week, when `sales.weekly` came from Square (Square leaves cash out) |
| `sales.season` | "census", "owner", "own" (a full year of the shop's own sales), or "none" |
| `sales.busy_months`, `.busy_up_pct`, `.slow_months`, `.slow_down_pct` | For "owner": month numbers, and how much above or below a normal month |
| `everyday.weekly` | Stock, supplies and small bills with no fixed date |
| `bills` | One entry for each dated bill, below |
| `money_coming` | One-time money expected: `name`, `amount`, `date`. Only money the owner is sure of |
| `owed_to_you` | `total` and `over_30` (more than 30 days late) |
| `advance` | A cash advance: `left_to_pay`, and `withheld_pct` when it is taken out of card sales before they reach the bank. When it is pulled from the bank account it is also a bill of kind "advance" |
| `test` | The hard test: `sales_down_pct` and `days_late` |

## Bills

`{"name": "Rent", "kind": "rent", "amount": 3100, "every": "month", "next": "2027-01-01"}`

- `kind`: payroll, payroll tax, sales tax, rent, loan, advance, card, insurance, utilities, owner, supplier, tax, license, other. `owner` is what they take for themselves.
- `every`: weekday, week, 2 weeks, twice a month, month, quarter, year, once.
- `next` is the next date it leaves the bank. Card and loan payments count in full, not only the interest.
- `left_to_pay` stops a loan or an advance when it is paid off.
- Give a bill found in a file a name the owner would use.

## How the forecast works

- **Sales** are what lands in the bank, so card fees are already out. Weekly sales are spread over the days money usually lands.
- **Season.** The Census publishes how each month compares with an average month for thirteen kinds of store. The observed sales are divided by their month's factor, and each coming month is multiplied by its own. The factors cover the whole country and include chains. A newer copy: save https://www.census.gov/retail/mrts/www/nadjusts.txt in the folder and run `cash_check.py factors FILE`. The built-in copy was revised December 16, 2026.
- **Cash you can use** is the balance minus sales tax, payroll tax and tips held. Between payments, the tax set aside grows with the tax bills in the plan and drops when they are paid.
- **The lowest day** of each week is checked, not only its end. A week can close fine and still bounce a payment on Tuesday.
- **The hard test** lowers sales and moves them a week later. Everyday spending is not lowered with them, because stock is often bought before sales drop.
- **The fixes** are run through the same arithmetic. The line under them says what the lowest day becomes.

## What to say, and what not to say

- **A gap in one or two weeks** is timing. The fixes on the page are usually enough to talk about.
- **More going out than coming in, most weeks,** is not timing. Say so gently. Credit buys time. The next session is Margin Check.
- **An advance.** Show what it takes each week. An SBA loan can refinance one only if it was turned into a term loan, that loan has been paid down for at least 24 months, and no new advance was taken since; an active advance is not eligible. That is in the SBA's lender manual, SOP 50 10 8.1, in effect October 1, 2026: https://www.sba.gov/document/sop-50-10-lender-development-company-loan-programs. An SBDC adviser can say whether it applies.
- **Late payroll tax.** The IRS says that using available funds to pay other creditors when the business cannot pay its employment taxes is an indication of willfulness, which can make a person responsible for the tax: https://www.irs.gov/businesses/small-businesses-self-employed/employment-taxes-and-the-trust-fund-recovery-penalty-tfrp. Late sales tax: the state's tax agency. Rules differ by state.
- **Monthly or faster.** The IRS sets how often payroll tax is deposited from the last lookback period: $50,000 or less is monthly, more is semiweekly (Publication 15). Ask the payroll service which one they are on. Do not decide it.
- **Free help:** a Small Business Development Center, https://americassbdc.org.
