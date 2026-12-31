# Phase 0: put Khaatirly online

Three free services. None of them asked for a card when this was written (2026-12-31).

| Part | Service | Limit to know |
|---|---|---|
| Database | Neon | 1 GB, sleeps after 5 idle minutes |
| API | Render | Sleeps after 15 idle minutes and takes about a minute to wake |
| App screens and live updates | Cloudflare Workers | 100,000 requests a day |

Vercel is not used: its free Hobby plan is for non-commercial use only.

## 1. Accounts

Create them with your personal email: [neon.com](https://neon.com), [render.com](https://render.com)
(sign in with GitHub) and [dash.cloudflare.com](https://dash.cloudflare.com/sign-up).

## 2. Database (Neon)

1. Create a project named `khaatirly` in the Singapore region, with database name `khaatirly`.
2. In the SQL Editor, create the app's limited user with a long password of your own:

   ```sql
   CREATE ROLE khaatirly_app LOGIN PASSWORD 'put-a-long-password-here';
   ```

   Do this **before** the first deploy. Otherwise the app user gets the local password, which is
   public on GitHub.
3. Copy the connection string (turn connection pooling off). You need it twice, both times
   starting with `postgresql+psycopg://`:
   - `MIGRATION_DATABASE_URL`: the string as Neon shows it (the owner user).
   - `DATABASE_URL`: the same, with `khaatirly_app` and your password.

## 3. Live updates (Cloudflare)

```powershell
cd C:\Users\Lenovo\Desktop\Personal\khaatirly\realtime
fnm use
npx wrangler login
npx wrangler deploy
```

Note the address it prints, such as `https://khaatirly-realtime.NAME.workers.dev`.

## 4. API (Render)

1. New, then Blueprint, then pick the `khaatirly` repository. It reads [render.yaml](../render.yaml).
2. Fill in: `DATABASE_URL`, `MIGRATION_DATABASE_URL`, `HUB_URL` (the address from step 3),
   `CORS_ORIGINS` as `["https://khaatirly-web.NAME.workers.dev"]`, and `GROQ_API_KEY`.
3. After the first deploy, open `https://khaatirly-api.onrender.com/v1/health` (use the address
   Render shows).
4. Copy `JWT_SECRET` and `HUB_PUBLISH_SECRET` from Render's Environment page into Cloudflare:

   ```powershell
   cd C:\Users\Lenovo\Desktop\Personal\khaatirly\realtime
   npx wrangler secret put JWT_SECRET
   npx wrangler secret put PUBLISH_SECRET    # paste HUB_PUBLISH_SECRET here
   ```

## 5. App screens (Cloudflare)

```powershell
cd C:\Users\Lenovo\Desktop\Personal\khaatirly\web
fnm use
$env:VITE_API_URL = "https://khaatirly-api.onrender.com"
$env:VITE_LIVE_URL = "wss://khaatirly-realtime.NAME.workers.dev/live"
npm run build
npx wrangler deploy
```

## 6. First restaurant

Run on your computer, pointed at the live database, in a new terminal that you close afterwards:

```powershell
cd C:\Users\Lenovo\Desktop\Personal\khaatirly\backend
$env:MIGRATION_DATABASE_URL = "paste the owner string from step 2"
uv run python -m app.cli create-restaurant --name "My Cafe" --code my-cafe --email you@example.com
```

## 7. Done when

`/v1/health` on Render, `/health` on the live-update address and the app's sign-in page all
open from your phone on mobile data. Then place one order.

Never put passwords or keys in a file that goes to GitHub.
