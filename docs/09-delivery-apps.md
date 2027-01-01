# Phase 7: online orders from food delivery apps

Research done on 1 January 2027. **Plan only, nothing here is built.** Prices and rules change, so
check them again before starting.

## What the owner wants

One "Online orders" section for the owner, showing orders from Swiggy, Zomato and other delivery
apps, so staff don't watch a separate tablet for each app.

## Can Khaatirly connect to the apps directly?

Not at our size.

| App | What we found |
|---|---|
| Zomato | Its POS API is for software companies with at least 500 restaurants or 50,000 orders a month. It also asks for a CERT-In security test report, ISO 27001, SOC 1 reports, 24×7 support and 99.999% uptime. [Source](https://www.zomato.com/developer/integration/docs/getting-started/prerequisites) |
| Swiggy | Has a partner developer portal but publishes no entry rules. Access is by agreement. |
| Uber Eats, DoorDash (outside India) | Need partner approval, agreements and certification. [Uber Eats](https://developer.uber.com/docs/eats/guides/getting-started), [DoorDash](https://developer.doordash.com/en-US/docs/marketplace/overview/getting_started/requesting_access) |

## Ways to do it

| Way | How it works | Cost found | Notes |
|---|---|---|---|
| A. By hand | Staff type the delivery order into Khaatirly | Free | Double typing, but works with any app from day one |
| B. Connector company | A middle company already linked to the apps sends each order to Khaatirly | See below | The realistic way to get orders automatically |
| C. ONDC | The restaurant joins an open network through a seller app | Commission per order, claimed about 8–11% [source](https://fandbos.com/guides/ondc-for-restaurants) | Running our own seller app needs an Indian company, PAN, TAN and ONDC certification |

Connector companies:

- [UrbanPiper](https://api-docs.urbanpiper.com/downstream): has an API for POS software (orders,
  status, menu, items on and off). Flat fee, price not published.
- [Restrologic Connect](https://restrologic.com/services/swiggy-zomato-integration): advertises
  ₹24,999 + GST once, then ₹4,999 + GST per outlet a year (1 to 9 outlets), for Swiggy, Zomato and
  Ownly. This is the vendor's own claim, and the product is new (November 2026).

## Build steps

**7a. By hand (build first, free)**
- Owner: an "Online orders" section on Home, with new, cooking and ready orders.
- Add an order: app (Swiggy, Zomato, other), the app's order number, dishes and amount.
- The kitchen sees it on the same board, marked with the app's name. No table, waiter or table bill.
- Money: delivery sales shown separately from dine-in, with the app's commission as a cost.

**7b. Through a connector (after a restaurant asks for it)**
- One incoming address for the connector's order messages, with each message's signature checked.
- Match the app's dish names to our menu once, and let the owner fix mismatches.
- Send back accepted, ready and sold-out.
- Keep secret keys on the server only, and handle a message arriving twice.

**7c. ONDC** only if restaurants ask for it.

## What is needed before 7b

- The restaurant's own partner accounts on Swiggy and Zomato.
- A contract with a connector company, and a decision on who pays its fee.
- A paid server. The free Render plan sleeps when unused, and a delivery order cannot wait for it to
  wake.
- An accountant's answer on who pays GST for app orders, so it is not counted twice.

**Done when:** a test order from each connected app reaches the kitchen board by itself, and its
status shows back in the app.
