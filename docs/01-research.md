# Research (2026-12-30)

Based on web searches. Many sources are vendor blogs, so confirm prices and legal points on official pages before relying on them.

## 1. Does this already exist?

Each part exists. A product combining all of them did not turn up in the searches, which is not proof that none exists.

| Product | What it does | Gap we can use |
|---|---|---|
| Square (US) | QR ordering on paid tiers, reported $49 to $149 per month per location | Priced for US venues |
| Toast (US) | Mobile Order & Pay, paid module, card fees on top | Tied to Toast POS and hardware |
| Sunday (US/EU) | Pay at table and split bill on top of an existing POS | Needs another POS |
| Petpooja (India) | Full POS, base plan reported at Rs 12,000 per year, QR ordering often an add-on | Complex for a small outlet |
| DotPe (India) | QR-first ordering, pricing not published | Opaque pricing |
| Restrofi, Bill Feeds (India) | Low-cost POS with QR ordering, about Rs 699 to 999 per month | No games found |
| TablePlay, Play at Your Table | Browser games from a table QR, including table vs table | Games only, no ordering or billing |

Sources: [QR platform comparison](https://get.ser.vi/blog/best-qr-code-ordering-system/), [US POS costs](https://menubeacon.com/blog/restaurant-pos-system-cost-usa), [Petpooja pricing](https://dineomai.com/blog/petpooja-pricing), [India POS comparison](https://billfeeds.com/blog/best-restaurant-pos-system-india.html), [TablePlay](https://tableplay.online/en-AU/restaurants), [Play at Your Table](https://playatyourtable.com/blog/games-while-waiting-for-food-operators-guide).

## 2. What US experience teaches

- Guests often dislike QR menus. A 2026 Toast survey of 850 adults reports only 1% preferred them ([Toast](https://pos.toasttab.com/blog/on-the-line/qr-code-menu-insights)).
- Complaints: hard to read and navigate, privacy worries, loss of atmosphere ([Restaurant Business](https://www.restaurantbusinessonline.com/technology/customers-really-dont-qr-code-menus), [Ipsos](https://www.ipsos.com/en-us/qr-code-menus-are-growing-even-less-popular)).
- Many venues moved to a mix of paper and QR.

What we do about it:
- Fast, large-text menu. No PDF, no app install, no sign-up, no phone number needed to order.
- A waiter can take the same order for a guest who does not want to use a phone.
- A "call waiter" button is always visible.

## 3. What makes Khaatirly different

1. **Order-unlocked table games.** Only tables with a live order can join, only within that restaurant. The owner can attach a capped reward such as a free dessert.
2. **Fair waiter dispatch.** A free waiter is picked, has 30 seconds to accept, then it moves on.
3. **Table PIN.** A photographed QR cannot be used to order from outside.
4. **Menu from a photo.** The owner uploads the paper menu, Claude drafts the items, the owner checks and publishes.
5. **Zero-commission UPI.** Money goes straight to the restaurant's UPI ID.
6. **Small-restaurant setup.** One person can go live from a phone.
7. **Indian menus.** Veg / non-veg / Jain / allergen filters, Hindi and English first.
8. **Honest wait time.** Live status and an estimate from recent kitchen timings.
9. **Split bill** by item or equally.

## 4. Rules that affect the design

| Topic | Finding | Effect |
|---|---|---|
| Service charge | CCPA guidelines, upheld by Delhi HC in March 2025: no automatic service charge; an appeal was reported pending ([SCC](https://www.scconline.com/blog/post/2026/01/13/ccpa-declares-mandatory-service-charge-restaurants-against-ccpa-guidelines/)) | Never added by default. Optional tip only, outside GST |
| GST | Commonly 5% without ITC (2.5% CGST + 2.5% SGST); 18% at specified premises; composition dealers issue a Bill of Supply ([ClearTax](https://cleartax.in/s/gst-composition-scheme-restaurants), [Rule 46](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter6/rule46_v1.00.html)) | Tax type is a per-restaurant setting. Confirm with a CA |
| UPI | NPCI has 2026 changes to merchant QR and intent rules ([circular](https://www.npci.org.in/uploads/UPI_Consolidated_Circular_f9c023a0ef.pdf)) | Use a merchant UPI ID; check current rules with the bank before launch |
| Personal data | DPDP core duties start 13 May 2027 ([timeline](https://www.india-briefing.com/news/india-dpdp-compliance-timeline-enforcement-2026-27-44740.html/)) | Collect a phone number only if the guest asks for the bill on it |
| Money games | India's 2025 online gaming law restricts them (from general knowledge, not searched here; confirm) | No stakes, no entry fee, no cash prizes |
| AdSense | Screens behind login need crawler access; non-content screens are a poor fit ([policy](https://support.google.com/adsense/answer/1346295)) | See the ads section in 06 |

## 5. Costs that are not free

| Item | Cost |
|---|---|
| Claude API | Haiku 5.5: $0.10 in / $0.50 out per million tokens (prompts up to 100K). Sonnet 5.6: $2 / $10 |
| WhatsApp Business API | About Rs 0.115 to 0.145 per bill message plus provider fees and GST; sources disagree |
| Domain | Yearly fee |
| Google Play | One-time developer fee (about $25) |
| Apple App Store | Yearly fee (about $99). Not planned; iPhone users use the PWA |
| Google Ads | Whatever budget is set |

## 6. Pricing idea (to test with real owners)

| Plan | Price | Includes |
|---|---|---|
| Free | Rs 0 | 1 outlet, 10 tables, ordering and UPI bill |
| Plus | Rs 499 per month | Unlimited tables, kitchen screen, games, reports |
| Pro | Rs 999 per month | AI menu import, multiple outlets, rewards |

## 7. Still unknown

- Real complaints about Petpooja and DotPe (searches returned none). Ask 5 to 10 restaurant owners before Phase 2.
- Whether owners will pay for games. The pilot must measure this.
- Exact free-tier limits on the day of deployment.
