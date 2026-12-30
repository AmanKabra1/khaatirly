# Data model and API

Money is stored as integer paise. Times are stored in UTC.

## 1. Tables

```mermaid
erDiagram
  restaurant ||--o{ staff : has
  restaurant ||--o{ dining_table : has
  restaurant ||--o{ category : has
  category ||--o{ menu_item : has
  menu_item ||--o{ item_option : offers
  dining_table ||--o{ table_session : opens
  table_session ||--o{ order : contains
  order ||--o{ order_item : has
  order ||--o{ waiter_task : creates
  table_session ||--o{ bill : produces
  bill ||--o{ payment : receives
  table_session ||--o{ game_player : joins
  game_match ||--o{ game_player : includes
  restaurant ||--o{ reward : defines
  restaurant ||--o{ audit_log : records
```

| Table | Key fields |
|---|---|
| restaurant | name, slug, gst_type, gst_rate, gstin, upi_id, auto_discount (kind, value, minimum, on/off), status, plan |
| staff | role, name, login, secret_hash, availability (free, busy, off) |
| dining_table | label, qr_token |
| table_session | pin_hash, status (open, billed, closed), opened_at |
| menu_item | name, price_paise, diet, allergens, photo_url, sold_out |
| order | status, idempotency_key, placed_by |
| order_item | name_snapshot, price_snapshot, qty, note |
| waiter_task | kind (serve, water, bill, help), status, offered_to, offer_expires_at |
| bill | invoice_no, created_by (auto or owner), subtotal, discount, cgst, sgst, tip, total, status |
| payment | method (upi, cash, card), amount, confirmed_by, reference |
| outbox | event type, payload, sent_at |

A super admin record sits outside any restaurant.

## 2. States

```
order:        placed -> accepted -> cooking -> ready -> served
                   \-> cancelled (with reason)
waiter_task:  queued -> offered -> accepted -> done
                           \-> expired -> queued
session:      open -> billed -> closed
bill:         issued -> paid | void
```

Accepting a task is one conditional update (`... WHERE status='offered' AND offered_to=:waiter`), so two waiters can never own it.

## 3. API (version 1)

| Method and path | Who | Does |
|---|---|---|
| POST /v1/guest/sessions | guest | QR token + PIN, returns guest token |
| GET /v1/guest/menu | guest | Menu for that restaurant |
| POST /v1/orders | guest, waiter | Place order |
| GET /v1/orders/{id} | guest, staff | Status |
| POST /v1/tasks | guest | Call waiter, water, bill |
| POST /v1/auth/login, /refresh | staff | Sign in |
| PATCH /v1/me/availability | waiter | Free / busy |
| POST /v1/tasks/{id}/accept, /pass, /done | waiter | Task actions |
| PATCH /v1/orders/{id}/status | kitchen | Move ticket |
| CRUD /v1/admin/categories, items, tables, staff | owner | Management |
| POST /v1/admin/menu-import | owner | Photo to draft items |
| POST /v1/sessions/{id}/bill | guest, waiter | Create the bill automatically (saved discount and GST applied) |
| POST /v1/admin/sessions/{id}/bill | owner | Create or reissue a bill with a chosen discount |
| GET /v1/bills/{id}/pdf | guest, staff | Download |
| POST /v1/bills/{id}/payments | waiter, owner | Confirm money received |
| GET /v1/admin/reports/daily | owner | Sales |
| CRUD /v1/platform/restaurants | super admin | Manage restaurants |

## 4. Live events

`order.created`, `order.status`, `task.offered`, `task.accepted`, `menu.sold_out`, `bill.issued`, `bill.paid`, `game.invite`, `game.move`, `game.over`.

Each client joins only its own channel: guest (its table), waiter (own id), kitchen, owner.

## 5. UPI QR

The bill shows a QR built from `upi://pay?pa={upi_id}&pn={name}&am={total}&cu=INR&tn={invoice_no}`, with the UPI ID printed below it. The app cannot know the payment succeeded from this alone; staff confirm it. A payment gateway with webhooks is a later option.
