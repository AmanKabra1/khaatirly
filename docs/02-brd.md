# Business Requirements Document

Version 0.2, 2026-12-30. Draft for owner review.

## 1. Problem

Small restaurants lose time taking orders and making bills. Guests wait with nothing to do and no idea when food will arrive. Existing systems are costly or complex.

## 2. Goals and success measures (pilot)

| Goal | Target |
|---|---|
| Faster ordering | Scan to placed order under 3 minutes |
| Faster billing | Bill on the guest's phone under 30 seconds after request |
| Guests use it | At least 50% of tables order by QR |
| Games add value | At least 25% of ordering tables play once |
| Reliability | No lost or duplicated orders |

## 3. Users

| Role | Who | Signs in |
|---|---|---|
| Super admin | Platform owner. Manages all restaurants | Email + password + 2-step code |
| Owner (admin) | Manages own restaurant | Email or Google |
| Waiter | Serves tables | Restaurant code + PIN |
| Kitchen | Prepares orders | Restaurant code + PIN |
| Guest | Orders at the table | No account |

A "hotel" in this document means any restaurant, cafe or hotel restaurant.

## 4. Features

Priority: M = must for first release, S = second, L = later.

### Guest
| ID | Feature | P |
|---|---|---|
| G1 | Scan table QR, enter table PIN, see menu | M |
| G2 | Search, categories, veg / non-veg / Jain filters, allergens | M |
| G3 | Cart with notes and add-ons; several phones share one table cart | M |
| G4 | Place order; live status and wait estimate | M |
| G5 | Call waiter, ask for water, ask for bill | M |
| G6 | Bill is created automatically with GST when asked for, without waiting for the owner; view and download it; pay by UPI QR or app link | M |
| G7 | Share bill (phone share sheet, WhatsApp link, email) | S |
| G8 | Split bill | S |
| G9 | Play games while waiting | S |
| G10 | Feedback, then Google review link shown to everyone | S |

### Owner
| ID | Feature | P |
|---|---|---|
| O1 | Restaurant profile, GST type, UPI ID | M |
| O2 | Add, edit, delete categories, items, prices, photos | M |
| O3 | Mark item sold out | M |
| O4 | Tables, printable QR cards | M |
| O5 | Staff and PINs | M |
| O6 | Bills: view, create by hand, add a discount, cancel with reason (history kept) | M |
| O11 | Set the automatic discount used on automatic bills; switch it on or off | M |
| O7 | Daily sales and top items | S |
| O8 | Import menu from photo or PDF with AI | S |
| O9 | Games on/off, rewards with a daily cap | S |
| O10 | Multiple outlets | L |

### Waiter
| ID | Feature | P |
|---|---|---|
| W1 | Free / busy switch | M |
| W2 | Receive an offered task, accept or pass | M |
| W3 | Complete the task; becomes free again | M |
| W4 | Take an order on a guest's behalf | M |
| W5 | Confirm cash or UPI received | M |

### Kitchen
| ID | Feature | P |
|---|---|---|
| K1 | Live ticket screen: new, cooking, ready | M |
| K2 | Sound alert; set preparation time | S |

### Super admin
| ID | Feature | P |
|---|---|---|
| S1 | Approve, suspend, remove restaurants | M |
| S2 | Plans and usage | S |
| S3 | Platform health and audit log | S |
| S4 | Ad slot on/off | L |

## 5. Business rules

1. Waiter dispatch: choose at random among free waiters with the fewest tasks today. Offer lasts 30 seconds, then goes to another. If none is free, it queues and the owner is alerted after 3 minutes.
2. A waiter with an accepted task is busy until they complete it or switch back to free with a reason.
3. The price on an order is copied at order time. Later menu changes do not alter it.
4. Invoice numbers are sequential per restaurant per financial year and never reused. Cancelled bills stay on record.
5. No automatic service charge.
6. A table session ends when the bill is paid. The next guests need the new PIN.
7. UPI payments by link or QR are not auto-verified in the first release. Staff confirm receipt before the bill is marked paid.
8. Games: only tables with an open order, same restaurant, opt-in, nickname only, no free-text chat, no money at stake. Stops when the session ends.
9. Meeting in person ("spots"): the app can suggest a games corner named by the owner, only after both tables accept. It never shows phone numbers or names.

### Billing, GST and discount

1. **Automatic bill:** when a guest or waiter asks for the bill, the system creates it at once from the table's orders. The owner does not need to do anything. Cancelled items are left out.
2. **Manual bill:** the owner can also create a bill for any table.
3. **Automatic discount:** the owner sets it once (percent or fixed amount, optional minimum order value). Every automatic bill that qualifies gets it. It is off by default.
4. **Owner's discount:** the owner can set a discount on a bill they create, or change an unpaid automatic bill. An issued bill is never edited: it is voided and a new one is issued, and both are kept.
5. Only the owner can set or change discounts. Guests and waiters cannot.
6. **GST** is calculated on the amount after discount, according to the restaurant's setting:

| Restaurant type | Document | Tax shown |
|---|---|---|
| Regular | Tax invoice | 5% (CGST 2.5% + SGST 2.5%) |
| Regular, specified premises | Tax invoice | 18% (CGST 9% + SGST 9%) |
| Composition | Bill of supply | None |
| Unregistered | Bill | None |

The rates and the type of each restaurant must be confirmed with a chartered accountant before real use.

## 6. Games (original designs)

| Game | How it plays | Phase |
|---|---|---|
| Guess the Dish | Clues appear one by one; first table to guess from the restaurant's own menu wins | 1st |
| Price Is Close | Guess the total of a mystery combo | 1st |
| Table Trivia | Short quiz, table against table | 2nd |
| Flavour Grid | Turn-based 5x5 board, claim spice tiles to make patterns | 2nd |

## 7. Non-functional requirements

- Works on 320px phones up to large kitchen screens; installable PWA.
- Menu usable within 2.5 seconds on 4G.
- Waiter and kitchen screens recover automatically after a network drop.
- One restaurant can never read another's data.
- Readable contrast, large touch targets, English and Hindi.
- Daily database backup.

## 8. Out of scope for first release

Delivery, inventory, accounting export, table reservation, card gateway, thermal printer integration, native iOS app.

## 9. Risks

| Risk | Handling |
|---|---|
| Guests avoid QR | Waiter can order for them; keep a paper menu |
| Weak restaurant Wi-Fi | Small pages, retry queue, clear "not sent" state |
| Fake "I have paid" | Staff confirmation required |
| Free tiers change or run out | Usage alerts; documented paid fallback |
| Wrong AI menu import (price, veg mark, allergen) | Owner must review every item before publishing |
| Games annoy diners or slow table turnover | Owner switch; games end when food is served (setting) |
