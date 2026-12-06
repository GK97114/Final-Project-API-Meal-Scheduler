# Diet Scheduler API

A FastAPI application for managing meal plans, planned meals, foods, nutrition goals, and provider-client relationships. It is a learning project with interchangeable in-memory and PostgreSQL storage backends.

## Project status

- Implemented: API routes, Pydantic request/response schemas, role-based access checks, in-memory services, SQLAlchemy repositories/database services, and PostgreSQL integration tests.
- Test status: the latest full test run passed **136 tests**; the conformance suite passed **75 tests**.
- Database setup: in database mode, application tables are currently created from SQLAlchemy metadata at startup. The `migrations/` directory is scaffolded but is not part of the current run workflow.
- Initial actors are not seeded automatically. Static bearer tokens only work when their configured user IDs point to persisted users with matching roles.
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

Protected requests require a matching persisted user record with the configured ID and role. The app does not create these actors on startup; `POST /users` is admin-protected and creates client users only. See [Local database setup](#local-database-setup) for a one-time development bootstrap.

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
|   `-- setup_database.sql    # PostgreSQL extensions and test database
|-- tests/
|   |-- conformance/          # HTTP, auth, OpenAPI, and business-rule checks
|   |-- integration/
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

Open [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) for Swagger UI or [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) for the public health endpoint. Memory storage starts empty and has no built-in actor seeding, so protected Swagger operations require users to be seeded in the in-memory store first. The automated conformance tests provide their own seeded test actors.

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

4. Start the API once so SQLAlchemy creates the application tables, then stop it with `Ctrl+C`:

   ```powershell
   python -m uvicorn app.main:app --reload
   ```

5. Add local test actors to `app_db`. In another PowerShell terminal, open a PostgreSQL prompt:

   ```powershell
   docker compose exec db psql -U postgres -d app_db
   ```

   Run this SQL only once in an empty development database; it returns the IDs to put in `.env`:

   ```sql
   INSERT INTO users (email, full_name, role)
   VALUES
       ('admin@example.com', 'Local Admin', 'admin'),
       ('provider@example.com', 'Local Provider', 'provider'),
       ('client@example.com', 'Local Client', 'client')
   RETURNING id, email, role;
   ```

6. Set `ADMIN_TEST_USER_ID`, `PROVIDER_TEST_USER_ID`, and `CLIENT_TEST_USER_ID` to the IDs returned for those roles. Restart the API, open `/docs`, click **Authorize**, and enter one of the configured token values. Swagger handles the `Bearer` scheme.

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
