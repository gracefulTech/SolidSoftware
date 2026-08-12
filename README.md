# Online Shop — Payment Endpoint

Take-home implementation of the **payment** part of an online shop: PostgreSQL schema, a Flask HTTP endpoint that starts payment for a cart, a mock payment provider, and automated tests.

## Stack

- Python 3.11+
- Flask + SQLAlchemy
- PostgreSQL
- pytest

## Project layout

```
app/
  api/              # HTTP endpoints
  providers/        # Payment provider (mock)
  services/         # Business logic
  models.py         # SQLAlchemy models
schema/
  001_base.sql      # Existing shop tables (users, carts, …)
  002_payments.sql  # Payment tables
tests/              # Endpoint tests
scripts/seed.py     # Sample data for local demo
```

## Assumptions

1. **Auth is out of scope.** The client sends `user_id` with the request. In production this would come from a session/JWT.
2. **Money is stored in integer cents** to avoid floating-point errors. Currency defaults to `USD`.
3. **Cart total is provided by an existing service.** `CartTotalService` represents that dependency. This task does not invent new pricing rules; the service simply sums `price_cents * quantity` for cart items.
4. **Each user has at most one stored card token** in `payment_details`.
5. **A cart can be paid successfully only once.** Failed attempts may be retried. After success the cart becomes `checked_out`.
6. **Mock provider behaviour:** card tokens starting with `tok_fail` are declined; all other tokens succeed.
7. **HTTP status codes:** `201` on success, `402` when the provider declines the card, `4xx` for validation/domain errors.

## SQL schema

### Base (already in the system)

See [`schema/001_base.sql`](schema/001_base.sql): `users`, `products`, `carts`, `cart_items`, `payment_details`.

### Payment (this task)

See [`schema/002_payments.sql`](schema/002_payments.sql):

| Column | Purpose |
|--------|---------|
| `cart_id` / `user_id` | What is being paid and by whom |
| `amount_cents` / `currency` | Charged amount |
| `status` | `pending` → `succeeded` or `failed` |
| `card_token` | Token used for the charge (snapshot) |
| `provider_transaction_id` | Id returned by the provider on success |
| `failure_reason` | Provider/domain reason on failure |

A partial unique index ensures at most one **succeeded** payment per cart.

## API

### `POST /api/v1/payments`

Start payment for a cart.

**Request**

```json
{
  "cart_id": 1,
  "user_id": 1
}
```

**Success (`201`)**

```json
{
  "payment": {
    "id": 1,
    "cart_id": 1,
    "user_id": 1,
    "amount_cents": 11597,
    "currency": "USD",
    "status": "succeeded",
    "provider_transaction_id": "txn_1_sa_4242",
    "failure_reason": null,
    "created_at": "...",
    "updated_at": "..."
  }
}
```

**Card declined (`402`)** — payment row is stored with `status=failed`.

**Common errors**

| Status | Meaning |
|--------|---------|
| 400 | Invalid body, empty cart, missing payment details |
| 403 | Cart does not belong to user |
| 404 | User or cart not found |
| 409 | Cart already checked out / already paid |

### `GET /health`

Liveness check.

## Setup

### 1. Create a virtualenv and install dependencies

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements-dev.txt
```

### 2. Start PostgreSQL

```bash
docker compose up -d
```

This starts Postgres on port `5432` and applies both SQL files from `schema/`.

### 3. Configure environment

```bash
copy .env.example .env   # Windows
# cp .env.example .env   # macOS / Linux
```

Default connection string:

```text
postgresql+psycopg://shop:shop@localhost:5432/shop
```

### 4. Seed sample data (optional)

```bash
python -m scripts.seed
```

### 5. Run the API

```bash
python run.py
```

Example request:

```bash
curl -X POST http://localhost:5000/api/v1/payments ^
  -H "Content-Type: application/json" ^
  -d "{\"cart_id\": 1, \"user_id\": 1}"
```

## Tests

Tests use an in-memory SQLite database (no Docker required):

```bash
pytest
```

With coverage:

```bash
pytest --cov=app --cov-report=term-missing
```

## Payment flow

```text
POST /payments
    → validate user + cart ownership + cart state
    → load card token from payment_details
    → ask CartTotalService for amount
    → insert payment (pending)
    → charge via MockPaymentProvider
    → mark succeeded (and check out cart) or failed
    → return payment
```
