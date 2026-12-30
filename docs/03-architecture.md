# Architecture

## 1. Stack

| Part | Choice | Why |
|---|---|---|
| Web app (all roles) | React, TypeScript, Vite, Tailwind, PWA | One codebase for phone, tablet, desktop |
| Marketing site | Astro (static pages) | Search engines can read it |
| API | Python 3.13, FastAPI, SQLAlchemy 2, Alembic, Pydantic | Fits AI work; already familiar |
| Live updates and game rooms | TypeScript on Cloudflare Durable Objects (WebSocket hibernation) | Available on the free plan; idle connections are not billed for duration |
| Database | PostgreSQL on Neon | Free tier, row-level security |
| Images | Cloudflare R2 | Free allowance; verify current limits |
| AI | Claude API (Anthropic Python SDK) | Menu import, menu questions, suggestions |
| Android | Trusted Web Activity wrapper of the PWA | Play Store without a second codebase |

### Why not Go or Rust for live updates?

A Go server holding open connections on Cloud Run is billed while connections stay open. The free allowance (about 180,000 vCPU-seconds, roughly 50 hours at 1 vCPU) is far less than a restaurant's monthly opening hours. Durable Objects avoid this. If learning Go or Rust matters more than cost, the live service can be swapped later, because it only has one job and a small interface.

### AI models

- Menu questions and suggestions: `claude-haiku-5-5` (lowest cost).
- Menu photo import: try `claude-haiku-5-5` first on real menu photos; use `claude-sonnet-5-6` if it misreads too much.
- AI is optional. Ordering and billing work with it switched off.

## 2. The big picture

```mermaid
flowchart LR
  G[Guest phone] --> W[PWA on Cloudflare]
  S[Waiter / kitchen / owner] --> W
  W -- HTTPS REST --> A[FastAPI on Cloud Run]
  W -- WebSocket --> R[Live hub: one Durable Object per restaurant]
  A --> D[(Neon PostgreSQL)]
  A -- publish event --> R
  A --> C[Claude API]
  A --> I[(R2 images)]
```

The database is the single source of truth. The hub only announces changes and runs game turns. If it goes down, screens fall back to refreshing every 10 seconds and no order is lost.

## 3. One order, from tap to database

```mermaid
sequenceDiagram
  participant G as Guest PWA
  participant R as Router
  participant S as OrderService
  participant Re as Repository
  participant DB as PostgreSQL
  participant H as Live hub
  G->>R: POST /v1/orders (session token, idempotency key)
  R->>R: validate body, check token and rate limit
  R->>S: place_order(command)
  S->>Re: load items and table session
  Re->>DB: SELECT (scoped to restaurant)
  S->>S: check sold out, compute prices from DB
  S->>Re: save order, items, waiter task, outbox event
  Re->>DB: one transaction, COMMIT
  S->>H: publish order.created
  H-->>G: order status
  H-->>H: kitchen and waiter screens update
  R-->>G: 201 order
```

Points that prevent bugs:
- The server computes all prices. The phone sends only item ids and quantities.
- The idempotency key stops a double tap from making two orders.
- The event is written to an outbox table in the same transaction, then sent. A failed send is retried.

## 4. Repository layout

```
khaatirly/
├── docs/                    planning and how-to documents
├── backend/
│   ├── app/
│   │   ├── main.py          creates the app, wires routers
│   │   ├── core/            settings, security, logging, errors
│   │   ├── api/v1/          routers: HTTP in and out only
│   │   ├── schemas/         request and response shapes (Pydantic)
│   │   ├── services/        business rules: orders, billing, dispatch, menu, games
│   │   ├── repositories/    all database queries
│   │   ├── models/          table definitions (SQLAlchemy)
│   │   └── integrations/    claude, storage, email, live hub, upi
│   ├── migrations/          Alembic database changes
│   ├── tests/               unit (services), integration (API + real Postgres)
│   └── Dockerfile
├── realtime/
│   └── src/                 Worker entry, RestaurantHub, game rules
├── web/
│   └── src/
│       ├── app/             routes, layouts, role guards
│       ├── features/        guest, kitchen, waiter, owner, superadmin, games, billing
│       ├── shared/ui/       buttons, sheets, inputs
│       ├── shared/api/      typed client generated from the API's OpenAPI file
│       ├── shared/live/     WebSocket connect and reconnect
│       ├── i18n/            English, Hindi
│       └── pwa/             service worker, manifest
├── site/                    Astro marketing site
├── infra/                   docker-compose for local run, deploy scripts
└── .github/workflows/       test and deploy
```

## 5. Backend layers

| Layer | May do | May not do |
|---|---|---|
| Router | Read request, check permission, call a service | Query the database, hold rules |
| Service | Apply rules, open the transaction | Know about HTTP |
| Repository | Query and save | Decide business outcomes |
| Model | Describe tables | Contain logic |

## 6. Frontend data flow

Screen -> feature hook -> API client -> server. Server data is cached with TanStack Query. A live event tells the screen which data to fetch again. Only the cart and UI choices are kept locally.

## 7. Tenancy and security

- Every business table has `restaurant_id`.
- PostgreSQL row-level security enforces it, in addition to repository filters.
- Staff use short-lived tokens with rotating refresh tokens; PINs and passwords are hashed with Argon2.
- Guest token is limited to one table session.
- Rate limits on PIN entry, ordering and waiter calls.
- Secrets only in environment variables; never in the web app or Git.

## 8. Running locally (first time: see README)

```
docker compose -f infra/docker-compose.yml up -d     # Postgres
cd backend  && uvicorn app.main:app --reload         # API on :8000
cd realtime && npx wrangler dev                      # live hub on :8787
cd web      && npm run dev                           # PWA on :5173
```
