# FastAPI Project Action Steps

This is the chronological, practical companion to [actionplan.md](actionplan.md). The action plan describes what the Diet Scheduler API should do; this document records how to establish, build, run, test, and deliver it.

## Phase 0: Project setup and decisions

### 0.1 Confirm the project shape

Keep HTTP routes, domain rules, persistence, and configuration separate. The current scaffold follows this layout:

```text
Final-Project/
|-- app/
|   |-- auth/
|   |-- database/
|   |-- models/
|   |-- repositories/
|   |-- routers/
|   |-- schemas/
|   |-- services/
|   |-- config.py
|   |-- dependencies.py
|   |-- exceptions.py
|   `-- main.py
|-- docs/
|   |-- actionplan.md
|   `-- actionsteps.md
|-- migrations/
|   |-- env.py
|   |-- script.py.mako
|   `-- versions/              # Generated migration revisions go here
|-- scripts/
|   `-- setup_database.sql
|-- tests/
|   |-- conformance/
|   |-- integration/
|   |-- unit/
|   `-- conftest.py
|-- .env                       # Local only; ignored by Git
|-- .env.example
|-- .gitignore
|-- alembic.ini
|-- docker-compose.yaml
|-- README.md
`-- requirements.txt
```

Each importable Python package needs an `__init__.py`. Keep `.env`, virtual environments, caches, and local database data out of source control.

### 0.2 Decide the storage boundary before implementing persistence

- The API and service layer should use the same domain behavior regardless of storage.
- `STORAGE_BACKEND=memory` is the Phase 1 development mode. It is process-local and loses data when the app restarts.
- `STORAGE_BACKEND=database` selects PostgreSQL services. Switching the setting selects a backend at application startup; it does not copy data between backends.
- Validate the setting and fail clearly for unsupported values. Do not scatter backend checks through route handlers.
- The current `.env.example` selects `memory`; set `STORAGE_BACKEND=database` and a test database URL only when moving to the PostgreSQL phase.

### 0.3 Know what each setup file does

- [requirements.txt](../requirements.txt) pins the Python environment.
- [docker-compose.yaml](../docker-compose.yaml) starts PostgreSQL only; it does not containerize the FastAPI application.
- [setup_database.sql](../scripts/setup_database.sql) creates PostgreSQL extensions and the test database. It does not create application tables.
- Alembic revisions create and evolve application tables. `alembic.ini` and `migrations/env.py` are initialized, but still need the real database URL and SQLAlchemy metadata configured.
- The Compose service exposes PostgreSQL on host port `54323`. A host-running app connects through `localhost:54323`; an app later running in Compose should use the database service name and container port.
- PostgreSQL initialization scripts run only when the data volume is first created. Editing the SQL file does not automatically rerun it against an existing volume.

### 0.4 Understand the installed Python libraries

These are the main libraries listed in the current requirements file, grouped by role. That file also pins transitive dependencies; those usually arrive as dependencies of the libraries below and do not need to be imported directly by application code.

| Purpose | Libraries | Use |
| --- | --- | --- |
| HTTP API | FastAPI, Uvicorn | Define the API and serve it as an ASGI application. |
| Settings and validation | Pydantic, pydantic-settings, python-dotenv, email-validator | Validate request/configuration data, load settings from environment files, and validate email fields. |
| Authentication | FastAPI `HTTPBearer` | Read the local static test token; this project does not use password login, JWTs, or token issuance. |
| PostgreSQL persistence | SQLAlchemy, psycopg | Map Python models to relational data and connect to PostgreSQL. |
| Schema changes | Alembic | Track, review, apply, and roll back database schema revisions. |
| Tests | pytest, pytest-cov, HTTPX, Hypothesis, Schemathesis | Run tests, measure coverage, exercise the API, generate test cases, and check OpenAPI conformance. |
| Code quality | Ruff, mypy | Lint/format Python code and optionally check types. |

Install dependencies into the project's virtual environment, not an unrelated system Python. On Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r .\requirements.txt
```

If the environment already exists, activate it and install from `requirements.txt`; do not recreate it just to run a command. An explicit interpreter path avoids ambiguity:

```powershell
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

### 0.5 Record the current setup commands

Run commands from the project root unless noted.

```powershell
# Check that the selected interpreter and dependencies are the project ones
python --version
python -m pip --version

# Start PostgreSQL when working on the database phase
docker compose config
docker compose up -d
docker compose ps
docker compose logs db

# Run the development API
python -m uvicorn app.main:app --reload
```

With the current `main.py`, verify `/health` and open `/docs` in a browser. To stop the database without removing its data, use `docker compose down`. `docker compose down -v` deletes the named database volume and its data; only use it when that data is disposable.

## Phase 1: Minimal working API

- Confirm package `__init__.py` files and the `app/main.py` FastAPI instance.
- Keep the initial `/health` endpoint as a smoke test; do not connect to PostgreSQL or add business routes yet.
- Add environment settings in `app/config.py`; never hardcode secrets in `main.py`.
- Configure pytest markers (`unit`, `integration`, `conformance`) and Ruff. Keep database settings optional in memory mode.
- Keep `CLIENT_TEST_TOKEN`, `PROVIDER_TEST_TOKEN`, and `ADMIN_TEST_TOKEN` local. `CLIENT_TEST_USER_ID`, `PROVIDER_TEST_USER_ID`, and `ADMIN_TEST_USER_ID` must identify persisted users with matching roles.
- Start the server with `python -m uvicorn app.main:app --reload`; check `/health` and `/docs`.
- Utilize ruff to lint for issues: `.\.venv\Scripts\python.exe -m ruff check .` and `.\.venv\Scripts\python.exe -m ruff format --check .` to check for errors and formating problems.
- Use `ruff check --fix` to fix problems, and `ruff format .` to fix formatting issues in Python

**Exit check:** the app imports, starts, serves its health endpoint, and the test/lint commands run in the selected virtual environment.

## Phase 2: Domain schemas and models

- Define domain entities, enums, and Pydantic request/response schemas from the design.
- To create the schemas, us pydantic import's `Basemodel`, `ConfigDict`, and `Field` library functions/variables to set a base for all schemas to follow, then apply all your buisness logic constraints towards being validated by pydantic
- Make sure that each CRUD function each schema has is created as well, including the Response as a class
- Validate important input rules at the schema boundary.
- Keep API schemas separate from persistence models so either backend can implement the same service contract.
- Add focused schema tests.
- Use `mapped[datatype] = mapped_column()` for DB fields
- Use `CheckConstraint` and `UniqueConstraint` inside models to verify DB behavior at model level and `ForeignKey()` for FK relationships

**Exit check:** invalid input is rejected consistently before it reaches service logic.

## Phase 3: In-memory services

- Define service interfaces/contracts for users, foods, goals, meal plans, planned meals/items, and provider-client assignments.
- Implement `InMemoryStore` and in-memory services behind those contracts. Create one store per app instance and share it across all in-memory services.
- Keep abstract service contracts in `base.py`, and implementations in their own modules such as `in_memory.py` and `database.py`.
- When importing an implementation from its package (for example, `from app.services.users import DatabaseUserService`), re-export it from that package's `__init__.py` and include it in `__all__`. Otherwise, import directly from the module (for example, `from app.services.users.database import DatabaseUserService`). Defining a class in a module does not automatically expose it from the package.
- After adding a package-level export, verify the exact import from the project root with `python -c "from app.services.users import DatabaseUserService; print(DatabaseUserService)"`.
- In-memory services implement business rules and raise domain exceptions from `app/exceptions.py`; do not rely on database constraints or defaults in this backend.
- Put business rules and ownership/assignment checks in services, not route functions.
- Unit service tests should instantiate a fresh `InMemoryStore` and call services directly. Cover normal behavior, conflicts, state transitions, user/assignment access, and referenced-resource deletion.

**Exit check:** core behavior works without a database and can be tested directly.

## Phase 4: Authentication and authorization

- Keep configuration in `app/config.py` (`BaseSettings` and cached settings); expose app services in `app/dependencies.py`.
- In `app/auth/users.py`, map each configured token to a `UserRole` and configured persisted user ID. Keep authentication roles aligned with model `Role` values (`client`, `provider`, `admin`).
- In `app/auth/dependencies.py`, use FastAPI `HTTPBearer`, `CurrentUser` for the token principal, and `CurrentActor` to load the persisted `User` through `UserService`. Reject an unknown token, missing actor, or token/actor role mismatch with `401`.
- Use `AdminUser` and role dependencies for role-only endpoint gates; pass the persisted `CurrentActor` to services that perform ownership or provider-assignment checks.
- Seed the configured users before using these routes. The create-user route creates clients, so it cannot bootstrap the configured admin or provider.

**Exit check:** authentication identifies the caller and authorization consistently limits access.

## Phase 5: HTTP routes

- Add routers for users, provider-client assignments, foods, goals, meal plans, planned meals, and meal items.
- Define service dependencies using `Annotated[..., Depends(get_*_service)]`. Routes validate/translate HTTP input and call services; keep business rules in services.
- Translate domain exceptions to HTTP responses in router handlers/helpers: typically `NotFoundError` → `404`, `ForbiddenError` → `403`, and `ConflictError` → `409`.
- Add pagination and filtering to list routes.
- Include every router from `app/main.py`; initialize the selected backend in the FastAPI lifespan and store its services on `application.state`.

**Exit check:** the API works end to end using the in-memory backend.

### Layer order and file responsibilities

Use this sequence when adding a resource or changing a behavior:

1. Define shared ORM models/enums and Pydantic request/response schemas.
2. Define the service contract in `app/services/<resource>/base.py`.
3. Implement and test `in_memory.py` against the shared `InMemoryStore`.
4. Add repository query/flush methods in `app/repositories/`.
5. Implement `database.py` with the same service contract. Database services own transaction boundaries; repositories flush but do not commit.
6. Add or update auth/access checks, then wire route dependencies and HTTP error mappings.
7. Register the backend service in `app/main.py` and include the router.
8. Add in-memory unit tests, then PostgreSQL integration tests, then OpenAPI conformance tests.

Useful existing symbols include `get_user_for_token`, `get_current_actor`, `get_*_service`, `require_client_read_access`, and `require_client_manage_access`. Prefer reusing these patterns over putting persistence or ownership logic directly in routes.

The current app selects services from `Settings.storage_backend`, shares one in-memory store across memory services, and shares one SQLAlchemy session factory across database services. `Base.metadata.create_all()` is currently used at database startup; use Alembic migrations for schema evolution rather than treating `create_all()` as a migration system.

## Phase 6: Standardized errors

- Define the Problem Details response schema and map domain exceptions to HTTP responses.
- Use consistent `401`, `403`, `404`, `409`, and `422` behavior.
- Document error responses in OpenAPI and test both status and response body.

**Exit check:** errors have a stable public format and match the API documentation.

## Phase 7: In-memory service unit tests

- Keep service unit tests in `tests/unit/services/`; create a fresh `InMemoryStore` for each test.
- Call service methods directly and verify results, state changes, domain exceptions, and role/assignment rules.
- Cover user and food CRUD/error cases, goal upsert/access, plan conflicts/access, meal transitions/items, and provider-client assignments.
- Do not use PostgreSQL or mock repositories in these in-memory service unit tests.

**Exit check:** service business rules work without HTTP or a database connection.

## Phase 8: PostgreSQL repository, service, and route integration tests

1. Start PostgreSQL with `docker compose up -d` and wait for its health check.
2. Use the dedicated disposable `app_db_test` database for tests; never point integration tests at development `app_db`.
3. Confirm the test `DATABASE_URL` uses host port `54323` for a host-running app. Keep the test data isolated and reset between tests.
4. Implement SQLAlchemy repositories and database services behind the same contracts used by in-memory services. Services own transaction/commit/rollback boundaries; repositories perform queries and `flush()`.
5. Update `migrations/env.py` to load the database URL from settings and import the model metadata. The generated `target_metadata = None` and placeholder `sqlalchemy.url` are not ready for autogeneration.
6. Create and review the first revision, then apply it:

   ```powershell
   .\.venv\Scripts\alembic.exe revision --autogenerate -m "initial schema"
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\alembic.exe current
   ```

7. Review every generated revision before applying it. Confirm unique/check/foreign-key constraints and any PostgreSQL-specific indexes are represented correctly.
8. Run repository and database-service integration tests against `app_db_test`, including constraint, transaction, rollback, and error-mapping behavior.
9. Run route integration tests against the app configured for the disposable PostgreSQL database, with persisted test actors matching the configured token IDs.
10. Add a database concurrency test for the unique meal-slot rule.

`alembic init migrations` creates the Alembic scaffolding; it does not create tables. `revision --autogenerate` requires imported SQLAlchemy models and non-`None` metadata. `upgrade head` requires a reachable database. Use `alembic history` to inspect revisions and `alembic downgrade -1` only when intentionally rolling back one revision.

**Exit check:** a fresh disposable PostgreSQL database can be bootstrapped, migrated, and used by repository, service, and route integration tests.

## Phase 9: OpenAPI conformance

- Run Schemathesis against `/openapi.json` for memory mode and database mode.
- Fix undocumented status codes, schema/response mismatches, and error-shape inconsistencies.

**Exit check:** generated API tests agree with the documented contract.

## Phase 10: Delivery

- Add an admin/provider/client seed workflow that is safe to rerun.
- Finish README setup, run, test, migration, and Swagger-authentication instructions.
- Run Ruff, unit tests, integration tests, and conformance tests in CI; provide PostgreSQL for database tests.
- Confirm `.env` and local database data are not committed.

**Exit check:** a new developer can install dependencies, start the required services, migrate the database, run the app, and execute the test suite using the documented steps.