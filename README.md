# Wiremit Transfer Request Service

A small FastAPI and PostgreSQL prototype for creating, retrieving, cancelling, and listing USD transfer requests. It records requests only: **it does not process payments or disburse money**.

## Business rules

- Transfer amount is USD 10.00 through USD 1,000.00, inclusive.
- Fee is 3% of the amount, rounded to cents using Decimal `ROUND_HALF_UP`, with a USD 2.00 minimum.
- Total is exactly amount plus fee.
- New requests are always `PENDING`. This service has no payment-processing endpoint.
- A recipient must belong to the customer creating the transfer.
- Permitted statuses are `PENDING`, `PAID`, `FAILED`, and `CANCELLED`.

The fee examples are USD 10.00 -> 2.00, USD 50.00 -> 2.00, USD 66.67 -> 2.00, USD 100.00 -> 3.00, and USD 1,000.00 -> 30.00.

## Technology

Python 3.12, FastAPI, Uvicorn, PostgreSQL 16, psycopg 3, pytest, and HTTPX. PostgreSQL stores money as `NUMERIC(12,2)`; the API accepts monetary amounts as decimal strings and returns amount, fee, and total as two-decimal strings.

## Data model

- `customers` stores synthetic customer identity and creation time.
- `recipients` belongs to one customer. A unique `(customer_id, id)` key supports the database ownership rule.
- `transfers` links one customer to one of that customer's recipients and stores amount, fee, total, status, and timestamp. A composite foreign key enforces recipient ownership even if a write bypasses the API.

`schema.sql` creates the tables and constraints. `seed.sql` creates 3 synthetic customers, 4 recipients, and 10 sample transfers. One customer has no transfer history. Pending records include both older-than-one-hour and recent examples.

## API

Interactive OpenAPI documentation is available at `http://localhost:8000/docs` after startup.

| Method and path | Behavior |
|---|---|
| `GET /health` | Runs `SELECT 1`; returns `{"status":"ok"}` or HTTP 503 if PostgreSQL is unavailable. |
| `POST /transfers` | Validates ownership and amount, calculates fee/total, and creates a `PENDING` request with HTTP 201. Invalid request/customer/recipient returns HTTP 400. |
| `GET /transfers/{id}` | Returns a transfer or HTTP 404. |
| `PATCH /transfers/{id}/cancel` | Atomically cancels a pending transfer; returns HTTP 404 if missing and HTTP 409 if its current state is not pending. |
| `GET /customers/{id}/transfers` | Lists transfers newest-first; supports `?status=PENDING`, `PAID`, `FAILED`, or `CANCELLED`. Unknown customer returns 404; invalid status returns 400. |

Example creation request:

```json
{
  "customerId": 1,
  "recipientId": 1,
  "amount": "100.00"
}
```

Expected money and state fields in the response:

```json
{
  "amount": "100.00",
  "fee": "3.00",
  "total": "103.00",
  "status": "PENDING"
}
```

## Run with Docker Compose

Prerequisites: Docker Desktop (or Docker Engine with Compose) and a free local TCP port 5432 and 8000. On Windows, run these commands from PowerShell in the repository root:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

The Compose file supplies safe local placeholder defaults, so `.env` is optional for startup. Replace its local password before using the database beyond a disposable local demo. The API waits for PostgreSQL's health check. Visit `http://localhost:8000/docs` when both services are running.

PostgreSQL executes `create-test-db.sql`, `schema.sql`, and `seed.sql` only when it initializes an empty data volume. These scripts do not rerun on an existing volume. To reset this local demo database and reload sample data:

```powershell
docker compose down -v
docker compose up --build
```

`docker compose down -v` is destructive: it deletes the local PostgreSQL volume and all data stored in it.

## Run tests

Create an isolated Python environment and install development dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

Fee and request-validation tests do not require PostgreSQL. Integration tests require a **disposable** PostgreSQL test database because the test fixture drops and recreates its `public` schema before testing. Compose creates `wiremit_transfers_test` for this purpose:

```powershell
$env:TEST_DATABASE_URL = "postgresql://wiremit_user:replace_me_locally@localhost:5432/wiremit_transfers_test"
python -m pytest -q
```

Use the password you configured in `.env`. Never point `TEST_DATABASE_URL` at a database containing data you need. If the test database is not configured, PostgreSQL integration tests are reported as skipped; that is not a full test-suite pass.

## SQL reports

Run the three queries in `queries.sql` against the main Compose database. In PowerShell:

```powershell
Get-Content .\queries.sql | docker compose exec -T db psql -U wiremit_user -d wiremit_transfers
```

1. Pending transfers older than one hour, with customer and recipient names.
2. Current-calendar-month amount and fee totals for every customer, ordered by amount descending. All statuses are included because the practical does not exclude any status.
3. Customers with no transfers.

## Assumptions and limitations

- USD only; no foreign-exchange conversion.
- Fee percentage is rounded to two decimal places with `ROUND_HALF_UP` before applying the minimum.
- Monthly totals include all transfer statuses.
- Unknown customer on transfer listing returns 404; unknown customer or recipient on creation returns 400.
- Authentication is not required by this practical. This prototype is not suitable for production or real money movement.
- Sample customer and recipient values are synthetic.

Production work would require authentication and authorization, idempotency, audit events, payment-provider integration and verification, reconciliation, operational monitoring, and compliance controls. None of those features are implemented here.