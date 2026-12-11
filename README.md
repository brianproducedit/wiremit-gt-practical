# Wiremit Transfer Request Service

A small FastAPI and PostgreSQL prototype for creating, retrieving, cancelling, and listing USD transfer requests. It records requests only: **it does not process payments or disburse money**.

## Assessment focus

I focused on backend engineering: a validated API, exact money handling, relational integrity, and tests. PostgreSQL, Docker Compose, and GitHub Actions support reproducible operation and verification. Swagger UI is the demonstration interface; a separate frontend is not required for this brief.

A detailed Windows PowerShell run/demo guide is available locally at `docs/LOCAL_SETUP_AND_DEMO.md`. The `docs/` directory is ignored by Git as requested, so this guide is not in the public clone; all reviewer-critical setup instructions are also included in this README.

## Business rules

- Transfer amount is USD 10.00 through USD 1,000.00, inclusive.
- Fee is 3% of the amount, rounded to cents using Decimal `ROUND_HALF_UP`, with a USD 2.00 minimum.
- Total is exactly amount plus fee.
- New requests are always `PENDING`. This service has no payment-processing endpoint.
- A recipient must belong to the customer creating the transfer.
- Permitted statuses are `PENDING`, `PAID`, `FAILED`, and `CANCELLED`.

The fee examples are USD 10.00 -> 2.00, USD 50.00 -> 2.00, USD 66.67 -> 2.00, USD 100.00 -> 3.00, and USD 1,000.00 -> 30.00.

## Technology and prerequisites

Python 3.12, FastAPI, Uvicorn, PostgreSQL 16, psycopg 3, pytest, and HTTPX. PostgreSQL stores money as `NUMERIC(12,2)`; the API accepts monetary amounts as decimal strings and returns amount, fee, and total as two-decimal strings.

For the Compose workflow, install Docker Desktop (or Docker Engine with Docker Compose) and have host ports 8000 and 5432 available. For local Uvicorn, Python 3.12 is required; Compose can run only the database. PowerShell commands below are run from the repository root.

## Data model

- `customers` stores synthetic customer identity and creation time.
- `recipients` belongs to one customer. A unique `(customer_id, id)` key supports the database ownership rule.
- `transfers` links one customer to one of that customer's recipients and stores amount, fee, total, status, and timestamp. A composite foreign key enforces recipient ownership even if a write bypasses the API.

`schema.sql` creates the tables and constraints. `seed.sql` creates 3 synthetic customers, 4 recipients, and 10 sample transfers. One customer has no transfer history. Pending records include both older-than-one-hour and recent examples.

## API

Interactive OpenAPI documentation is available at [`http://localhost:8000/docs`](http://localhost:8000/docs) after startup.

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

## Quick start with Docker Compose

On the first run, copy the placeholder environment file and build/start both services:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
```

For later runs, `docker compose up -d` starts the existing images; use `docker compose up --build -d` after changing the Dockerfile or dependencies. The Compose file has placeholder defaults, so `.env` is optional, but never use these demo credentials outside a disposable local environment. The API waits for PostgreSQL's health check.

Check service status and follow logs:

```powershell
docker compose ps
docker compose logs -f api
```

Open [`http://localhost:8000/docs`](http://localhost:8000/docs) (the Swagger UI page, including its `#` anchor) and try the example requests below. Stop the services without deleting the database volume using `docker compose down`.

If port 5432 is already occupied, choose a host port before startup and use the same port in database URLs:

```powershell
$env:POSTGRES_PORT = "5433"
docker compose up --build -d
```

The API container still connects to `db:5432` on the Compose network; local tools connect to `localhost:5433`.

PostgreSQL executes `create-test-db.sql`, `schema.sql`, and `seed.sql` only when it initializes an empty data volume. These scripts do not rerun on an existing volume. To reset the local database and reload sample data, first make sure you do not need anything stored in that volume:

```powershell
docker compose down -v
docker compose up --build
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

For the complete suite, start PostgreSQL with Compose. The full tests use a **disposable** `wiremit_transfers_test` database; `tests/conftest.py` drops and recreates its `public` schema on each run. Never point `TEST_DATABASE_URL` at a database containing data you need.

```powershell
docker compose up -d db
$env:TEST_DATABASE_URL = "postgresql://wiremit_user:replace_me_locally@127.0.0.1:5432/wiremit_transfers_test"
python -m pytest -q
```

Replace the username, password, and port in `TEST_DATABASE_URL` if you changed the corresponding Compose values. When the test database is configured correctly, all 32 tests should run and pass. If it is not configured, PostgreSQL integration tests are reported as skipped; skipped integration tests are not a full-suite pass. The local fixture rebuilds only the test database; it does not truncate the main demo database.

## Run Uvicorn locally

Use this workflow when you want hot reload and a local Python server while PostgreSQL stays in Docker. Do not start the Compose API service at the same time because both would use port 8000.

Start only the database service (it initializes the schema/sample rows and test database on a fresh volume):

```powershell
docker compose up -d db
docker compose ps
```

In the same PowerShell session, configure the local host connection URL. This example matches the checked-in `.env.example`; change it if you edited the local Compose credentials or host port:

```powershell
$env:DATABASE_URL = "postgresql://wiremit_user:replace_me_locally@127.0.0.1:5432/wiremit_transfers"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Keep that terminal open while the server runs. Open [`http://localhost:8000/docs`](http://localhost:8000/docs) in a browser. Stop Uvicorn with `Ctrl+C`; stop PostgreSQL with `docker compose down` when finished.

To run the tests from another PowerShell terminal, activate the same virtual environment, set the disposable test database URL, and run pytest:

```powershell
cd "C:\path\to\wiremit-gt-practical"
.\.venv\Scripts\Activate.ps1
$env:TEST_DATABASE_URL = "postgresql://wiremit_user:replace_me_locally@127.0.0.1:5432/wiremit_transfers_test"
python -m pytest -q
```

## Swagger walkthrough

At [`http://localhost:8000/docs`](http://localhost:8000/docs), use **Try it out** for each endpoint:

1. `GET /health` should return HTTP 200 and `{"status":"ok"}`.
2. `POST /transfers` with this valid request should return HTTP 201. Save the returned `id` for the next calls:

   ```json
   {
     "customerId": 1,
     "recipientId": 1,
     "amount": "100.00"
   }
   ```

   The response should show `fee: "3.00"`, `total: "103.00"`, and `status: "PENDING"`.

3. Try `POST /transfers` with `"amount": "9.99"`; it should return HTTP 400 with a clear validation message.
4. `GET /transfers/{id}` with the saved ID should return the created request.
5. `PATCH /transfers/{id}/cancel` with the same ID should return HTTP 200 and `CANCELLED`. Repeating cancellation should return HTTP 409.
6. `GET /customers/{id}/transfers?status=CANCELLED` should list that customer's cancelled request. An unknown customer returns 404; an unsupported status returns 400.

## SQL reports

Run the three queries in `queries.sql` against the main Compose database. In PowerShell:

```powershell
Get-Content .\queries.sql | docker compose exec -T db sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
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

## Presentation and submission

The local run/demo guide contains a ten-minute sequence and detailed implementation explanations. Be prepared to explain the code yourself: AI assistance is allowed by the brief, but the candidate must understand every submitted line.

Submit the public repository URL by email to `hr@wiremit.com` with subject `GT Practical: Brian Kofu`. The submission is the repository link, not a ZIP or cloud-drive attachment. The roadmap and study guides under ignored `docs/` are local planning aids and are not part of the public repository.