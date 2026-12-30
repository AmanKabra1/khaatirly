# Khaatirly

QR table ordering, waiter dispatch, billing and between-table games for restaurants and hotels.

**Status: Phase 1 (menu, table QR, ordering, kitchen) works on a local computer. Nothing is deployed yet.**

"Khaatirly" comes from *khaatir*, the warm care shown to a guest. A web search on 2026-12-30 found no app or company with this name, and khaatirly.com was not registered. Trademark and Play Store checks are still to be done.

## Read in this order

| File | What it answers |
|---|---|
| [01-research.md](docs/01-research.md) | Who already does this, what is different, costs and rules |
| [02-brd.md](docs/02-brd.md) | Business requirements: users, features, rules, success measures |
| [03-architecture.md](docs/03-architecture.md) | Services, folders, how a request travels from screen to database |
| [04-data-and-api.md](docs/04-data-and-api.md) | Tables, order states, endpoints, live events |
| [05-phases.md](docs/05-phases.md) | Build order, with a "done when" test for each phase |
| [06-deploy-and-growth.md](docs/06-deploy-and-growth.md) | Free hosting, PWA, Play Store, Search Console, ads, security |

## One-paragraph summary

A guest scans the QR on the table and orders in the browser with nothing to install. The kitchen sees the ticket, a free waiter is picked and notified, and the bill is generated with a UPI QR. While waiting, tables that have ordered can play short games against other tables in the same restaurant. The owner manages menu, tables, staff and bills. The platform admin manages all restaurants.

## Decisions waiting for the owner

1. Name: Khaatirly (decided).
2. Live updates service: TypeScript on Cloudflare (recommended, free) or Go/Rust (more learning, costs more to keep running). See [03-architecture.md](docs/03-architecture.md).
3. First pilot restaurant, and its GST type (regular, composition or unregistered).
4. GitHub repository: private or public.

## Run it on your computer

Needs Docker Desktop (running), Python 3.13 with uv, and Node 22.19 or newer. If `node -v` shows an older version, run `fnm use 26.15.0` in that terminal first.

Terminal 1, database and API:

```powershell
docker compose -f infra/docker-compose.yml up -d --wait   # database on port 5440
cd backend
uv sync
uv run alembic upgrade head
uv run python -m app.cli demo                             # once; prints the owner password
uv run uvicorn app.main:app --reload
```

Terminal 2, live updates:

```powershell
cd realtime
npm install
copy .dev.vars.example .dev.vars
npm run dev
```

Terminal 3, the app:

```powershell
cd web
npm install
npm run dev -- --host
```

Open http://localhost:5173 and sign in as `owner@demo.test`.

**To test with a phone** on the same Wi-Fi, open the `Network:` address that terminal 3 prints, sign in, and go to Manage, then Tables. The QR codes then point to that address. Windows may ask you to allow Node through the firewall (private networks only).

**Try an order:** open a table on the Kitchen screen, scan that table's QR, enter the PIN, and place an order.

**Scan a menu:** Manage, then Menu, then **Scan menu**. Take a photo, choose one, or paste the text. Without a key, a free reader runs in the browser (printed menus only).

**Free AI reading with Groq** (better on photos):

1. Create a key at https://console.groq.com/keys.
2. Put it in `backend/.env` as `GROQ_API_KEY=...`. That file is never committed; do not share the key.
3. In `backend`, run `uv run python -m app.cli check-ai`. It should print `OK`.
4. Restart the API so it reads the new key.

The free limits are low (about 10 photos a minute and 100 a day when checked on 2026-12-30) and the model is a preview that Groq can withdraw. `ANTHROPIC_API_KEY` uses Claude instead (paid). If both are set, Groq is used.

For your own restaurant: `uv run python -m app.cli create-restaurant --name "My Cafe" --code my-cafe --email you@example.com`

Tests: `uv run pytest` in `backend`, `npm test` in `web` and `realtime`.
