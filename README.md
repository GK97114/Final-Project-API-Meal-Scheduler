# Diet Scheduler API

A FastAPI application for managing meal plans, planned meals, foods, nutrition goals, and provider-client relationships. It is a learning project with interchangeable in-memory and PostgreSQL storage backends.

## Project status

- Implemented: API routes, Pydantic request/response schemas, role-based access checks, in-memory services, SQLAlchemy repositories/database services, and PostgreSQL integration tests.
- Test status: the latest full test run passed **137 tests**; the conformance suite passed **75 tests**.
- Database setup: in database mode, application tables are currently created from SQLAlchemy metadata at startup. The `migrations/` directory is scaffolded but is not part of the current run workflow.
- The app does not seed actors automatically. Use [the PostgreSQL demo seeder](scripts/seed_demo_data.py) for local Swagger data; static bearer tokens still require the matching user IDs in `.env`.
- Ruff check and format checks have passed for `tests/conformance`. Repository-wide Ruff checks currently report existing lint and formatting findings outside that folder.

## How it works

FastAPI routes handle HTTP requests, schemas validate request and response data, and services enforce business rules and ownership. The application chooses one service implementation at startup based on `STORAGE_BACKEND`.

```mermaid
flowchart LR
    Client["HTTP client / Swagger"] --> API["FastAPI routes"]
    API --> Auth["Bearer authentication<br/>role and ownership checks"]
    API --> Schemas["Pydantic schemas"]
    Auth --> Services["Shared service contracts"]
    Schemas --> Services
    Services -->|STORAGE_BACKEND=memory| Memory["In-memory services"]
    Memory --> Store["InMemoryStore<br/>process-local data"]
    Services -->|STORAGE_BACKEND=database| Database["Database services"]
    Database --> Repositories["SQLAlchemy repositories"]
    Repositories --> Sessions["SQLAlchemy sessions"]
    Sessions --> PostgreSQL[("PostgreSQL")]
```

### Storage backends

| Backend | Configuration | Behavior |
| --- | --- | --- |
| In-memory | `STORAGE_BACKEND=memory` | Uses one shared `InMemoryStore` per app instance. Data is lost when the process stops. No users are seeded automatically. |
| PostgreSQL | `STORAGE_BACKEND=database` | Uses database services and repositories backed by SQLAlchemy sessions. Tables are created from model metadata when the app starts. |

Switching the backend requires restarting the app. It does not copy data between backends.

### Authentication and roles

Authentication is intentionally limited to local static bearer tokens for development and tests. It is **not production authentication**: there are no passwords, login flow, JWTs, token expiry, or token issuance.

Each configured token maps to a role and user ID:

| Role | Typical permissions |
| --- | --- |
| `admin` | Manage users and provider-client assignments; broad access to resources. |
| `provider` | Manage shared foods, goals, and meal plans for assigned clients. |
| `client` | Access their own data and mark their own meals eaten or skipped. |

Protected requests require a matching persisted user record with the configured ID and role. The app does not create these actors on startup; `POST /users` is admin-protected and creates client users only. The PostgreSQL seeder creates local admin, provider, and client actors without using the API.

### API areas

Open `/docs` after starting the app for the complete interactive API contract.

| Area | Routes |
| --- | --- |
| Health | `GET /health` |
| Users | `/users` |
| Foods | `/foods` |
| Nutrition goals | `/clients/{client_id}/goals` |
| Meal plans | `/meal-plans` |
| Meals and meal items | `/meals`, `/meal-plans/{meal_plan_id}/meals`, `/meals/{meal_id}/items` |
| Provider-client assignments | `/providers/{provider_id}/clients` |

Business rules include unique user emails and provider-client assignments, one active plan per client, meal dates within plan bounds, one meal per type per day per plan, and restricted transitions for finalized meals. Unauthorized requests return `401`, insufficient role access returns `403`, unavailable or inaccessible resources return `404`, domain conflicts return `409`, and invalid request data returns `422`.

## Project structure

```text
.
|-- app/
|   |-- auth/                 # Static-token and role dependencies
|   |-- database/             # SQLAlchemy engine/session setup
|   |-- models/               # Shared SQLAlchemy models and enums
|   |-- repositories/         # PostgreSQL queries and persistence
|   |-- routers/              # FastAPI HTTP endpoints
|   |-- schemas/              # Pydantic request/response models
|   |-- services/
|   |   |-- */base.py         # Service contracts
|   |   |-- */in_memory.py    # In-memory implementations
|   |   `-- */database.py     # Database implementations
|   |-- config.py             # Environment-backed settings
|   |-- dependencies.py       # Shared FastAPI dependencies
|   |-- exceptions.py         # Domain exceptions
|   |-- in_memory_store.py    # Process-local shared store
|   `-- main.py               # App creation, lifespan, backend selection
|-- docs/
|   |-- actionplan.md
|   `-- actionsteps.md
|-- migrations/               # Alembic scaffold; not used by current workflow
|-- scripts/
|   |-- setup_database.sql    # PostgreSQL extensions and test database
|   `-- seed_demo_data.py     # Idempotent local PostgreSQL demo data
|-- tests/
|   |-- conformance/          # HTTP, auth, OpenAPI, and business-rule checks
|   |-- integration/
|   |   |-- test_demo_seed.py # Seeder idempotency
|   |   |-- repositories/
|   |   `-- routers/
|   `-- unit/                 # Auth, schema, and service tests
|-- .env.example
|-- docker-compose.yaml
|-- pytest.ini
`-- requirements.txt
```

## Clone and install

Requirements: Git, Python 3.11 or newer, and (for PostgreSQL runs) Docker Desktop with Docker Compose.

```powershell
git clone https://github.com/GK97114/Final-Project-API-Meal-Scheduler.git
Set-Location Final-Project-API-Meal-Scheduler

py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r .\requirements.txt
Copy-Item .env.example .env
```

Edit `.env` for your chosen backend. `.env` is local configuration and must not be committed. Keep test tokens unique and local; do not use them as real credentials.

## Run with in-memory storage

In `.env`, use:

```dotenv
STORAGE_BACKEND=memory
DATABASE_URL=
```

Then start the API:

```powershell
python -m uvicorn app.main:app --reload
```

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for Swagger UI or [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) for the public health endpoint. Memory storage starts empty and has no built-in actor seeding; the PostgreSQL demo seeder does not apply to it. To add demo data in memory mode later, seed the new `InMemoryStore` in the memory branch of the app lifespan after creating the store/services and before yielding control. That setup must run on every startup because memory data is discarded when the process stops. The automated conformance tests seed their own test actors.

## Local database setup

The database backend is the practical option for manually trying authenticated routes in Swagger because user records can be added directly to PostgreSQL.

1. In `.env`, set the database backend and local connection URLs. The Compose file uses host port `54323` and defaults the local PostgreSQL password to `postgres`; replace that password in the URL if you override it.

   ```dotenv
   STORAGE_BACKEND=database
   DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:54323/app_db
   TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:54323/app_db_test
   ```

2. Set `CLIENT_TEST_TOKEN`, `PROVIDER_TEST_TOKEN`, and `ADMIN_TEST_TOKEN` to unique local-only values. Set the corresponding `*_TEST_USER_ID` values after creating the users below.
3. Start PostgreSQL:

   ```powershell
   docker compose up -d
   docker compose ps
   ```

   The one-time `scripts/setup_database.sql` initialization creates extensions and `app_db_test`; it does not create application tables. Docker only runs initialization scripts when the data volume is first created.

4. Run the demo seeder from the repository root:

   ```powershell
   python -m scripts.seed_demo_data
   ```

   It creates the application tables from SQLAlchemy metadata if needed, then adds any missing demo users (admin, provider, assigned client, and unassigned client), a provider assignment, foods, a goal, an active plan, meals, and meal items. It is safe to rerun: existing matching records are reused and not overwritten. The script refuses to run unless `DATABASE_URL` points to PostgreSQL database `app_db`; it never seeds `app_db_test`.

5. Copy the three role IDs printed by the seeder into `ADMIN_TEST_USER_ID`, `PROVIDER_TEST_USER_ID`, and `CLIENT_TEST_USER_ID` in `.env`. Set each role's local-only token to a non-empty value if you have not already.
6. Start the API and open `/docs`:

   ```powershell
   python -m uvicorn app.main:app --reload
   ```

   Click **Authorize** and enter one of the configured token values. Swagger handles the `Bearer` scheme. The seeder only creates baseline data; you can add or modify resources through Swagger afterward.

Stop PostgreSQL without deleting its data with `docker compose down`. `docker compose down -v` deletes the database volume; only use it if the local data is disposable and you want the initialization scripts to run again.

## Tests and quality checks

Run commands from the repository root with the virtual environment active, or use the explicit `.venv\Scripts\` paths:

```powershell
python -m pytest tests\unit -q
python -m pytest tests\integration -q
python -m pytest tests\conformance -q
python -m pytest -q
```

Repository and route integration tests require PostgreSQL and `TEST_DATABASE_URL` pointed at the dedicated `app_db_test` database. The test fixtures drop/recreate mapped tables and clear test data; **never point `TEST_DATABASE_URL` at `app_db` or another database containing data you need**. If `TEST_DATABASE_URL` is unset, the PostgreSQL integration tests skip.

Conformance tests use an in-memory FastAPI app and cover:

- Generated GET response checks with Schemathesis.
- The served `/openapi.json` document and expected routes, methods, schemas, and status codes.
- Bearer authentication, role permissions, and ownership boundaries.
- Negative request/path validation and domain/business-rule failures.

Lint and formatting checks for the conformance suite:

```powershell
.\.venv\Scripts\ruff.exe check tests\conformance
.\.venv\Scripts\ruff.exe format --check tests\conformance
```

## Project notes

- `scripts/setup_database.sql` prepares PostgreSQL extensions and the separate test database; database-backed app startup creates application tables from SQLAlchemy metadata.
- In-memory and PostgreSQL backends use the same mapped models and service contracts, but data is not synchronized between them.
- `docs/actionplan.md` and `docs/actionsteps.md` contain additional design and implementation notes.
