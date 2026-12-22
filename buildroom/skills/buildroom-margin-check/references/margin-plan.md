# The plan file: MarginCheck/margin.json, and the files it reads

Open this when a field or a file is unclear. Money is in dollars. `null` means "not known", never zero.

## Fields

| Field | What goes in it |
|---|---|
| `days` | How many days the sales cover. The page turns them into a month |
| `total_sales` | All sales in those days, before tax and tips. If the ten items are not everything, the rest is assumed to earn the same share, and the page says so |
| `items` | Up to ten. Each has the fields below |
| `card` | Best: `all_in_pct`, last month's card fees divided by last month's sales, times 100. Or `rate_pct`, `per_sale`, `average_sale` and `share_on_cards_pct`. Empty: 2.6% + 15 cents, marked assumed |
| `labor.wage` | What the people who do the work are paid an hour |
| `labor.employer_extra_pct` | Payroll taxes and required insurance on top of wages, from their payroll report. Empty: 11%, marked assumed |
| `labor.billable_pct` | For services: of the hours paid for, the percent billed to customers. 30 of 40 is 75 |
| `owner.hours_per_week`, `owner.wage` | The owner's hours in the shop, and what they would pay someone else to do that work |
| `overhead_month` | Fixed bills for a month: rent, utilities, insurance, software, and wages not tied to one item. Do not include the owner's pay |
| `time_is_the_limit` | true when they turn work away for lack of hours |
| `what_if` | Prices to show on the page. `whatif --keep` fills it |

**Each item:** `name`, `kind` ("product" or "service"), `sold`, `net_sales` (after discounts and refunds, before tax and tips), `price` (what is posted), `goods_cost` (what they pay for one), `waste_pct` (the percent of what they buy that is thrown out, broken or given away), `supplies` (bag, cup, label), `minutes` of work, `who` ("staff" or "owner"). Beside most of them is a `_source`: "yours" or "assumed". Set "assumed" whenever the owner did not give the number.

Put a wage in one place only. If staff minutes are on the items, leave those hours out of `overhead_month`.

## How the page works it out

- **It costs you** = goods, plus waste, supplies, card fee and work. With 12% waste, something that costs $1.45 really costs $1.65, because more is bought than sold.
- **You keep each** = what they get for one (after the usual discounts) minus that. **Margin** is that as a part of the price. **Markup** is that on top of the cost. Same dollars, two percents.
- **Ranked by the dollars left in a month,** or by what each hour of work brings in when time is the limit.
- **Service work** is costed on billed hours. If 60% of paid hours are billed, each billed hour carries the other 40%.
- **Price change.** Sales that can be lost = the extra per sale divided by the new amount left per sale. Wages are left out of this one on purpose, because staff are usually paid whether or not one more is sold. That gives the smaller, safer number.
- **Starting guesses:** Square's published in-person rate, 2.6% + 15 cents, read December 22, 2026 (https://squareup.com/help/us/en/article/5068-what-are-square-s-fees). Legally required benefits of $2.08 on wages of $18.36 an hour in private service jobs, September 2026, which is about 11% (https://www.bls.gov/news.release/ecec.t04.htm). Neither is a benchmark to grade a shop by.

## Files it knows

| File | How sure | What it gives |
|---|---|---|
| Square item sales, or items detail | Column names seen in a real export | How many sold and the sales. No cost |
| Square item library | **Not confirmed.** Shows three lines and waits for a yes | Price and unit cost, if the owner filled it in |
| Shopify orders and products | Shopify's own help pages | Orders: how many and the sales. Products: price and cost per item |
| Lightspeed Retail item list (R-Series, X-Series) | Lightspeed's help page; a sample file | Cost and price. R-Series writes 0 for a blank cost: treated as not known |
| Clover item list | **Not confirmed.** Shows three lines and waits | Cost and price, if filled in |
| QuickBooks product and service list | QuickBooks' own help page | Purchase cost and sales price |
| My_Items.csv | Made by this tool | All of it, in one line per item |

Anything else: ask which columns are the item, how many sold, the sales and the cost, then `--columns "file name:item=0,sold=3,sales=5,cost=6"` (counting from 0).

Items are matched by SKU, then by name and size. Read sales and costs in one command so they can be matched. Two sales files that cover the same days would count twice: read one.
