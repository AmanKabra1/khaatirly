# Offers and gifts for groups: case study

Status: **built.** The names and prices are examples.

## The question

Several people can scan one table's QR. Who has "visited", and who gets a gift? We must not give a gift for every scan.

## How it worked before

| Step | Before |
|---|---|
| Scan only | Nothing is saved |
| A phone places an order | That phone gets one visit for this table sitting |
| "Get my gift" | Allowed if **anyone** at the table has ordered and the phone has enough visits |
| Who is recognised | The phone (a random code kept in its browser). No name or number |

### Gaps

1. **Gift without ordering.** Riya only scans while Asha orders. Riya can still claim a first-visit gift.
2. **One table, many gifts.** Five friends order from five phones and can claim five gifts.
3. **Visit without paying.** An order that is cancelled or never paid can still count.
4. **Quick repeats.** Two sittings on one day count as two visits.

## The rules

| No. | Rule | Closes gap |
|---|---|---|
| 1 | Only a phone that **ordered** can claim a gift | 1 |
| 2 | **One gift per table** for each sitting | 2 |
| 3 | A visit counts only after the **bill is paid** | 3 |
| 4 | At most **one visit per phone per day** | 4 |
| 5 | The owner sets a **minimum bill** for each gift | Very small orders made only for the gift |

The person scanning sees nothing new to fill in. Staff still hand over the gift and tap **Given**.

Each phone gets a particular gift **once**. After claiming the kulfi, that phone sees "You have received this gift" on later visits.

## Case study: Spice Garden

The owner, Meera, sets two gifts:

| Gift | From visit | Minimum table order |
|---|---|---|
| Free kulfi | 2 | ₹300 |
| Free dessert platter | 5 | ₹800 |

### Day 1: first visit

Asha, Neel and Riya sit at T2. Asha orders ₹420, Neel orders ₹100, Riya only reads the menu. The bill of ₹520 is paid.

| Person | Visits after paying | Gift today |
|---|---|---|
| Asha | 1 | None: kulfi starts at visit 2 |
| Neel | 1 | None |
| Riya | 0 | None: she did not order |

### Day 8: they return with Karan

All four order from their own phones, ₹900 in total, at table T4. The table does not matter, only the phone.

| Person | This visit | Can claim kulfi? |
|---|---|---|
| Asha | 2nd | Yes |
| Neel | 2nd | Yes, until Asha claims it |
| Riya | 1st | No |
| Karan | 1st | No |

Asha taps **Get my gift** first. Staff see "T4: Free kulfi". Neel now sees "Already taken for this table", and keeps the right to claim it on a later visit.

### Day 8, evening: Asha comes again

She orders and pays. It is the same day, so her count stays at 2.

### Day 15: one person orders for everyone

Only Karan orders, for all four. Only Karan gets a visit. The others can read the menu freely but earn nothing.

## Trying to cheat

| Attempt | Result with these rules |
|---|---|
| Scan many times | Nothing is counted |
| Order, then cancel | Not paid, so not counted |
| Order one tea for a gift | Below the minimum bill |
| Everyone claims | One gift for the table |
| Clear the browser | The count restarts at zero, so they lose progress. A gift set from visit 1 could be claimed again, so start gifts from visit 2 |

## What this cannot do

- Someone with a new phone starts again from zero.
- One person with two phones counts as two people.
- Recognising a person across phones needs a verified mobile number. That costs money for each message and asks guests for personal data, so it is not proposed now.
- Offers such as "10% off desserts" are shown to the guest but not applied to the bill. Staff apply them.

## One person orders for the group

Only that phone ordered, so only that phone gets the visit and can claim the gift. The table's total still counts towards the minimum bill. Friends who only scanned see "Order from this phone first".
