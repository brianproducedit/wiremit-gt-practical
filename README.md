# Wiremit Transfer Request Service

A small FastAPI and PostgreSQL prototype for creating, retrieving, cancelling and listing USD transfer requests. It records requests only: **it does not process payments or disburse money**.

## Assessment focus

**Chosen assessment focus: backend engineering.** The project emphasizes API validation, exact money handling, relational integrity and automated tests, with PostgreSQL, Docker Compose and GitHub Actions supporting reproducible operation. Swagger UI provides the demonstration interface; a separate frontend is not required for this brief.

This README includes the setup, test, API and SQL commands needed to run and demonstrate the project from a public clone.

## Business rules

- Transfer amount is USD 10.00 through USD 1,000.00, inclusive.
- Fee is 3% of the amount, rounded to cents using Decimal `ROUND_HALF_UP`, with a USD 2.00 minimum.
- Total is exactly amount plus fee.
- New requests are always `PENDING`. This service has no payment-processing endpoint.
- A recipient must belong to the customer creating the transfer.
- Permitted statuses are `PENDING`, `PAID`, `FAILED` and `CANCELLED`.

The fee examples are USD 10.00 -> 2.00, USD 50.00 -> 2.00, USD 66.67 -> 2.00, USD 100.00 -> 3.00 and USD 1,000.00 -> 30.00.

## Technology and prerequisites

Python 3.12, FastAPI, Uvicorn, PostgreSQL 16, psycopg 3, pytest and HTTPX. PostgreSQL stores money as `NUMERIC(12,2)`; the API accepts monetary amounts as decimal strings and returns amount, fee and total as two-decimal strings.

Install Docker Desktop (or Docker Engine with Docker Compose). The default host ports are 8000 for the API and 5432 for PostgreSQL; both can be changed in `.env` if already in use. Python 3.12 is needed only to run the test suite locally. PowerShell commands below are run from the repository root.

## Data model

- `customers` stores synthetic customer identity and creation time.
- `recipients` belongs to one customer. A unique `(customer_id, id)` key supports the database ownership rule.
- `transfers` links one customer to one of that customer's recipients and stores amount, fee, total, status and timestamp. A composite foreign key enforces recipient ownership even if a write bypasses the API.

`schema.sql` creates the tables and constraints. `seed.sql` creates 3 synthetic customers, 4 recipients and 10 sample transfers. One customer has no transfer history. Pending records include both older-than-one-hour and recent examples.

## API

Interactive OpenAPI documentation is available at [`http://localhost:8000/docs`](http://localhost:8000/docs) after startup.

| Method and path | Behavior |
|---|---|
| `GET /health` | Runs `SELECT 1`; returns `{"status":"ok"}` or HTTP 503 if PostgreSQL is unavailable. |
| `POST /transfers` | Validates ownership and amount, calculates fee/total and creates a `PENDING` request with HTTP 201. Invalid request/customer/recipient returns HTTP 400. |
| `GET /transfers/{transfer_id}` | Returns a transfer or HTTP 404. |
| `PATCH /transfers/{transfer_id}/cancel` | Atomically cancels a pending transfer; returns HTTP 404 if missing and HTTP 409 if its current state is not pending. |
| `GET /customers/{id}/transfers` | Lists transfers newest-first; supports `?status=PENDING`, `PAID`, `FAILED` or `CANCELLED`. Unknown customer returns 404; invalid status returns 400. |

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

## Quick start with Docker Compose

On the first run, copy the environment file and start the complete application:

```powershell
Copy-Item .env.example .env
docker compose up -d
```

Compose reads the PostgreSQL name, user, password and host port, plus the API host port, from `.env`. It passes the matching database URL to the API, which connects to PostgreSQL over the Compose network. The API starts after the database health check succeeds. Keep the sample credentials for local use only.

The API source folder is mounted into the container and Uvicorn watches it for changes. Save a Python file under `app/` and the API reloads automatically; no rebuild or restart is needed for application code changes. Follow startup, reload, request and error logs with:

```powershell
docker compose ps
docker compose logs -f api
```

Open [`http://localhost:8000/docs`](http://localhost:8000/docs) and try the example requests below. Press `Ctrl+C` to stop following logs; this does not stop the containers. Stop the stack without deleting database data using `docker compose down`.

If host port 8000 is already in use, set this in `.env` and open `http://localhost:8001/docs` instead:

```dotenv
API_PORT=8001
```

Rebuild the API image only after changing its dependencies or Dockerfile:

```powershell
docker compose up --build -d
```

If host port 5432 is already occupied, set `POSTGRES_PORT` in `.env` to an available port, for example:

```dotenv
POSTGRES_PORT=5433
```

Then run `docker compose up -d`. The API still connects to `db:5432` on the Compose network; local tools connect through the configured host port.

PostgreSQL executes `create-test-db.sql`, `schema.sql` and `seed.sql` only when it initializes an empty data volume. These scripts do not rerun on an existing volume, and changing `.env` does not change the credentials stored in an existing database volume. To reset the local database and reload sample data, first make sure you do not need anything stored in that volume:

```powershell
docker compose down -v
docker compose up -d
```

`docker compose down -v` is destructive: it deletes the local PostgreSQL volume and all data stored in it. Do not run it if you need to keep local database data.

## Run tests locally

Create an isolated Python environment and install the pinned development dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
```

For fee and request-validation tests that do not need a database:

```powershell
python -m pytest tests/test_fees.py tests/test_validation.py -q
```

For the complete suite, start the Compose stack so its PostgreSQL database is available. The tests use a **disposable** `wiremit_transfers_test` database; `tests/conftest.py` drops and recreates its `public` schema on each run. Never point `TEST_DATABASE_URL` at a database containing data you need.

```powershell
docker compose up -d
$env:TEST_DATABASE_URL = "postgresql://wiremit_user:replace_me_locally@127.0.0.1:5432/wiremit_transfers_test"
python -m pytest -q
```

Replace the username, password and port in `TEST_DATABASE_URL` if you changed the corresponding Compose values. When the test database is configured correctly, all 32 tests should run and pass. If it is not configured, PostgreSQL integration tests are reported as skipped; skipped integration tests are not a full-suite pass. The local fixture rebuilds only the test database; it does not truncate the main demo database.

## Swagger walkthrough

At the Swagger URL from Quick Start (`http://localhost:8000/docs` by default), use **Try it out** for each endpoint:

1. `GET /health` should return HTTP 200 and `{"status":"ok"}`.
2. `POST /transfers` with this valid request should return HTTP 201. Save the returned `id` for the next calls:

   ```json
   {
     "customerId": 1,
     "recipientId": 1,
     "amount": "100.00"
   }
   ```

   The response should show `fee: "3.00"`, `total: "103.00"` and `status: "PENDING"`.

3. Try `POST /transfers` with `"amount": "9.99"`; it should return HTTP 400 with a clear validation message.
4. `GET /transfers/{transfer_id}` with the saved ID should return the created request. The path's `transfer_id` identifies the same transfer represented by `id` in the response body.
5. `PATCH /transfers/{transfer_id}/cancel` with the same ID should return HTTP 200 and `CANCELLED`. Repeating cancellation should return HTTP 409.
6. `GET /customers/{id}/transfers?status=CANCELLED` should list that customer's cancelled request. An unknown customer returns 404; an unsupported status returns 400.

## SQL reports

With the Compose database running, run all three queries against the main sample database. From PowerShell in the repository root:

```powershell
Get-Content -Raw .\queries.sql | docker compose exec -T db psql -U wiremit_user -d wiremit_transfers
```

1. Pending transfers older than one hour, with customer and recipient names.
2. Current-calendar-month amount and fee totals for every customer ordered by amount descending. All statuses are included because the practical does not exclude any status.
3. Customers with no transfers.

The command uses the default database user and name from `.env.example`. If you changed `POSTGRES_USER` or `POSTGRES_DB`, replace those two arguments with the values used to initialize the database. Existing database volumes retain their original role and database even if `.env` changes.

## Scope

- USD only; no foreign-exchange conversion.
- Fee percentage is rounded to two decimal places with `ROUND_HALF_UP` before applying the minimum.
- Monthly totals include all transfer statuses.
- Unknown customer on transfer listing returns 404; unknown customer or recipient on creation returns 400.
- Authentication and real money movement are outside this project's scope; the API records transfer requests only.
- Sample customer and recipient values are synthetic.

## Next steps

If the service were extended beyond this practical, sensible next work would be authentication and authorization, idempotency for transfer creation, an audit trail, and verified payment-provider events with reconciliation. None of these are implemented here.
