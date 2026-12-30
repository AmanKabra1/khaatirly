# Deployment, PWA and growth

## 1. Hosting for the first release

| Part | Service | Free limit to watch |
|---|---|---|
| Web app and site | Cloudflare (static assets) | Static requests free; build limits apply |
| Live hub | Cloudflare Workers + Durable Objects | 100,000 requests a day |
| API | Google Cloud Run, scale to zero | About 2 million requests a month; needs a billing account with a card, so set a budget alert |
| Database | Neon | About 100 compute-hours a month per project, 1 GB |
| Errors | Sentry free tier | Event quota |
| CI/CD | GitHub Actions | Minutes on private repos |

Expect a short delay on the first request after a quiet period (Cloud Run and Neon both sleep). A pilot can open the app before service starts. Before charging customers, move to paid tiers with no sleep.

Deploy flow: push to a branch -> tests -> merge to `main` -> migrate database -> deploy API, hub, web -> smoke test.

## 2. PWA and screens

- Installable, with icon and offline shell.
- Menu is cached for reading offline. Orders are never shown as sent until the server confirms.
- Web push for waiters; on iPhone this works only after "Add to Home Screen".
- Layouts: phone 320-480px (guest, waiter), tablet 768-1024px (kitchen, waiter), desktop 1280px+ (owner, super admin), large TV (kitchen).

## 3. Android

Wrap the PWA as a Trusted Web Activity and publish on Google Play. New personal developer accounts may have to run a closed test first; check the current rule before planning a launch date.

## 4. Google Search Console

1. Buy a domain and verify it in Search Console.
2. Publish the marketing site with a sitemap, page titles and structured data.
3. Give each restaurant an optional public menu page with `Restaurant` and `Menu` structured data. This helps the restaurant be found and helps us.
4. Keep table, staff and admin pages out of search (`noindex`).

## 5. Ads

**Google Ads (to win restaurants):** run search ads to the marketing site, for terms such as "QR menu for restaurant". Start with a small daily budget and track sign-ups as the conversion.

**Ads inside the app (AdSense):** planned as a slot on the guest waiting screen and public menu pages, switched by the super admin, never on staff, billing or payment screens. Apply only after the public pages have real content. Risk: AdSense may reject app-like screens, and ads for rival food businesses would upset restaurant owners, so keep it off for paying restaurants. The owner's own offers can use the same slot and earn more trust.

## 6. Marketing

- A free plan and a "set up in 10 minutes" video.
- A printed table card that carries the Khaatirly name.
- Visit local restaurants in person for the first ten.
- A "game night" offer the restaurant can post on social media.

## 7. Security and privacy checklist

- [ ] HTTPS only, strict content security policy
- [ ] Row-level security tested
- [ ] Rate limits on PIN and login
- [ ] Image uploads checked by type and size
- [ ] No secrets in Git
- [ ] Privacy notice; delete a phone number on request
- [ ] Backup restored once as a test
- [ ] Audit log for price changes, discounts and voided bills
