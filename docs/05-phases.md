# Build phases

Each phase ends deployed and tested. The next one starts after its "done when" test passes.

| Phase | Builds | Done when |
|---|---|---|
| 0. Foundation | Repo, local Docker, database migrations, CI, empty deploys of API, hub and web | A health check works on the live URLs |
| 1. Menu and ordering | Owner sign-in, menu and tables, QR cards, table PIN, guest menu and cart, kitchen screen | A real phone order appears on the kitchen screen |
| 2. Waiter and billing | Free/busy, task dispatch, GST bill, PDF, UPI QR, payment confirmation, super admin basics | One full meal from scan to paid bill, with two waiters |
| 3. Pilot | PWA polish, all screen sizes, Hindi, error handling, backups, monitoring | One real restaurant runs for two weeks with no lost order |
| 4. Games | Lobby, Guess the Dish, Price Is Close, rewards, owner controls | Two tables finish a match on separate phones |
| 5. AI and extras | Menu photo import, suggestions, split bill, reports, feedback | An owner imports a real menu and publishes after review |
| 6. Growth | Marketing site, Search Console, Google Ads, Play Store app, plans and billing | Site indexed; app listed |
| 7. Online delivery orders | Owner section for Swiggy, Zomato and other app orders: by hand first, then through a connector company ([details](09-delivery-apps.md)) | An app order reaches the kitchen board and shows in the money page |

## Tests in every phase

- Unit tests for prices, tax, invoice numbering and dispatch.
- Integration tests against real PostgreSQL, including one restaurant trying to read another's data.
- Two people placing and accepting at the same time.
- Browser test (Playwright) of the guest flow at phone, tablet and desktop widths.

## Before Phase 1

- [ ] Owner approves the BRD and the open decisions in the README.
- [ ] Talk to 5 restaurant owners or waiters and note what slows them down.
- [ ] Get one real paper menu and one sample bill from the pilot restaurant.
- [ ] Sketch the guest, kitchen and waiter screens.

## Phase 1 status (2026-12-30)

Built and tested on a local computer. A browser test placed an order from a 320px phone view and it reached the kitchen screen. Still to do before the "done when" test: a real phone, and deployment.

Differences from the plan, to revisit:

- Each phone has its own cart; orders join the same table. A shared cart is not built.
- Item photos are not built.
- Live events are sent after saving, without an outbox. Screens also refresh every 10 to 30 seconds.
- The table PIN is stored readable so staff can see it again. It lasts only while the table is open, and 10 wrong tries lock it.
- The web app's API types are written by hand, not generated.
- Sign-in tokens are kept in the browser's local storage.
- The order table is named `customer_order`. Staff sign-in is `POST /v1/auth/owner` and `/v1/auth/staff`.

## Menu scanning (brought forward from Phase 5, 2026-12-30)

The owner photographs a menu or pastes text, checks the drafts, then adds them. Existing items are never overwritten. Without an API key a free on-device reader (Tesseract, English only) is used. With a key, Claude reads the photo (`MENU_AI_MODEL`, default `claude-opus-5-6`; `claude-haiku-5-5` costs far less and is worth comparing on real menus). The AI path is tested with a stand-in only, not against the real API.

## Added after Phase 1: service bell and Wi-Fi

- Guests tap the bell for a waiter, water, the bill, spoons and napkins, table cleaning or help.
- Calls show on the Kitchen screen until someone taps Done. Closing the table clears them.
- The owner sets the Wi-Fi under Manage, then Wi-Fi. Only guests at an open table can see it.
- Phase 2 will send these calls to a free waiter. "Bring the bill" only calls staff until billing exists.


## Added after Phase 1: returning guests, offers and gifts

- The owner adds offers and gifts under Offers & gifts, each from a chosen visit number.
- Guests see them first, with their last order and a button to add it again.
- A gift can be claimed after ordering. It shows on the Kitchen screen until staff tap Given.
- No name or phone number is asked. The phone keeps a random key, and the guest can tap Forget me.
  So a new phone or cleared browser data counts as a first visit.
- Offers are only shown. They will change the bill automatically once billing is built.
- Password and PIN fields have an eye button.

## Built from Phase 2: table PINs and waiters

- Each table has a PIN printed under its QR code, so guests start without staff. The owner can
  change one table's PIN, or turn this off and have staff open tables with a new PIN each time.
  A printed PIN can be photographed, so an order could be sent from outside the restaurant.
- Orders and bell calls go to an on-duty waiter with the fewest tasks, up to the owner's limit.
  The rest wait. The owner can raise the limit or give any task to any on-duty waiter.
- Waiters have their own screen. The owner has a live floor view. Guests see their order's progress.
- Not built: offering a task for accept or pass, and alerts for a long wait.

Phase 1 check passed on 2026-12-31: an order placed from a real phone reached the server.

## More built from Phases 2 and 4 (2026-12-31)

- A table keeps one waiter for all its orders and calls until the bill is paid.
- The bill is made with GST and the owner's discount when asked. The guest picks UPI, cash or card,
  and staff confirm the money, which closes the table. The owner can also make a bill.
- Waiting guests see food lines and can play Guess the Dish against other tables.
- Not built: PDF download, sharing the bill, split bill, super admin, other games, game rewards.
- Deploy files and steps are ready: [07-phase-0-steps.md](07-phase-0-steps.md).

Install prompt (2026-12-31): staff see it after signing in, guests only from their second visit.
The installed app opens the staff screen, or asks a guest to scan the table QR.

## Staff profiles (2027-01-01)

- Each signed-in person can change their name, mobile number and password or PIN.
- The owner sees staff names, numbers and the last 10 changes under Manage, then Staff. Passwords and
  PINs are never shown or recorded.

## Order approval and alerts (2027-01-02)

- Orders wait for the owner's approval before the kitchen sees them. The owner can switch this off
  under Manage, then Floor.
- Each kind of news has its own sound: approval, new order, food ready, table calling, money.
- Staff can turn on phone notifications, which arrive with the app closed. The signing key is made
  from `JWT_SECRET`, so changing that secret means turning notifications on again.
- Kitchen counters, a staff activity view for the owner, and a split question after paying.
- Not built: super admin. Restaurants are created with the command line.
