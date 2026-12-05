# Bring Them Back: choosing and writing the messages

For most local businesses the cheapest next sale is someone who has already bought. This session gives the owner a small set of messages for those people, spread across the year, and stops well short of pestering them.

Nobody can say how many customers a message will bring back. Say so. The page asks the owner to count, and counting is how they find out.

## The campaigns

`comeback.py catalog` lists them.

| Campaign | When it goes | An offer? | What it is for |
|---|---|---|---|
| Thank you | After a visit or a finished job | No | The one message everyone is glad to get. It asks for nothing. |
| We miss you | When someone has not been back for a set number of days | Allowed | A reason to return, for people who have drifted. |
| It is about that time | A set number of days after a visit | Allowed | For anything with a natural interval: a service, a trim, a check-up, a refill. |
| Know someone? | After a good visit | No | Asks a happy customer to pass the name on. |
| Happy birthday | In their birthday month | Allowed | Only where the business holds the date because the customer gave it for this. |
| Seasonal (up to four) | In a month the owner chooses | Allowed | The times of year this business is busiest, or wants to be. |

Start with the thank-you and one way back. Add the rest when those have run for a month. Four seasonal messages a year is the ceiling, and many businesses need two.

## Writing them

- **Subject:** what a person would write. "It has been a while", not "WE MISS YOU!!!". Under fifty characters shows whole on a phone.
- **Body:** three or four short paragraphs. Who it is from, why they are hearing from you, one thing they can do, the owner's name.
- **One link at most,** and only the business's own booking or order link.
- **No name tags.** `{first_name}` and brackets are refused: a broken tag is worse than "Hello".
- **Text messages** are off unless the customer agreed to marketing texts. When on, each names the business and says how to stop.

## Offers

An offer is optional. When there is one:

- `offer.what` is exactly what the owner will honor, for everyone who asks.
- `offer.ends` is a real end: a date, or "30 days after it is sent". The message tells the customer the same.
- No "last chance", "act now", "only 3 left" or "while supplies last". Say when it ends and leave it there.
- The thank-you and the referral ask carry no offer. A thank-you with a coupon is an advert.

## Reviews and referrals

Never offer anything in return for a review: not a discount, not a prize draw entry. The checker refuses a message that mentions a review and a reward together. Asking for a review is the Search and Answer Engine's work, and it asks everyone the same way.

A referral ask is just an ask. If the owner wants to thank people who send a friend, that is their choice and their words; in a regulated profession they check their own rules first.

## The pace

`rhythm.most_per_month` is the most messages one customer gets in a month. Two by default; the checker flags three or four and refuses more seasonal messages in one month than the cap.

## What the checker refuses, and why

- **No reason these people can be contacted,** or a reason that describes a bought, scraped or found list.
- **Email on, with the rules unconfirmed,** or no footer saying how to stop, or no postal address in it.
- **Texts on, without the customer's agreement to marketing texts and the rules confirmed.**
- **An offer mentioned in a message but not written down,** or an offer with no end, or an end the message does not state.
- **Pressure, promises, shouting subjects, name tags, dashes, or a link that is not the business's own.**
- **A review and a reward in the same message.**
- **Nothing to count, or nobody to count it.**

## Regulated businesses

For a health, legal or financial business, set `business.regulated` to true. No message mentions why the person came in. The owner checks their own profession's rules on contacting past clients before anything is sent; say so, and do not interpret those rules for them.
