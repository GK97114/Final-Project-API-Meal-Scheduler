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
|   |-- middleware/
|   |-- repositories/
|   |-- routers/
|   |-- schemas/
|   |-- services/
|   |-- config.py
|   |-- dependencies.py
|   |-- in_memory_store.py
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
|-- pytest.ini
|-- README.md
`-- requirements.txt
```

Each importable Python package needs an `__init__.py`. Keep `.env`, virtual environments, caches, and local database data out of source control.

### 0.2 Decide the storage boundary before implementing persistence

- The API and service layer should use the same domain behavior regardless of storage.
- `STORAGE_BACKEND=memory` is the Phase 1 development mode. It is process-local and loses data when the app restarts.
- `STORAGE_BACKEND=database` selects PostgreSQL services. Switching the setting selects a backend at application startup; it does not copy data between backends.
- Validate the setting and fail clearly for unsupported values. Do not scatter backend checks through route handlers.
- The current `.env.example` selects `memory`; set `STORAGE_BACKEND=database` and `TEST_DATABASE_URL` when running PostgreSQL integration tests.

### 0.3 Know what each setup file does

- [requirements.txt](../requirements.txt) pins the Python environment.
- [docker-compose.yaml](../docker-compose.yaml) starts PostgreSQL only; it does not containerize the FastAPI application.
- [setup_database.sql](../scripts/setup_database.sql) creates PostgreSQL extensions and the test database. It does not create application tables.
- The project currently creates application tables from SQLAlchemy metadata. Alembic files are present as scaffolding but migrations are out of scope for the current workflow.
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
| Schema changes | Alembic (scaffold only) | Installed/scaffolded but not used in the current workflow; database integration tests create tables from SQLAlchemy metadata. |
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

For your manual API walkthrough, start the app with `python -m uvicorn app.main:app --reload` and use `/docs` to exercise the routes in Swagger. To stop the database without removing its data, use `docker compose down`. `docker compose down -v` deletes the named database volume and its data; only use it when that data is disposable.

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
- Build shared schemas with Pydantic's `BaseModel`, `ConfigDict`, and `Field`; apply input-shape and value constraints at this boundary.
- Define the appropriate `Create`, `Update`, and `Response` schemas for each resource; keep HTTP schema validation distinct from business rules enforced by services.
- Validate important input rules at the schema boundary.
- Keep API schemas separate from persistence models so either backend can implement the same service contract.
- Add focused schema tests.
- Use SQLAlchemy's `Mapped[datatype]` annotations with `mapped_column()` for mapped fields.
- Use `CheckConstraint`, `UniqueConstraint`, and `ForeignKey` for database invariants and relationships; independently enforce relevant rules in memory services.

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

- Domain exceptions are mapped to HTTP error statuses, with route and conformance tests covering the observed `401`, `403`, `404`, `409`, and `422` behavior.
- A common RFC 9457 Problem Details response schema is not implemented and is outside the current testing workflow; tests check the API's existing error response shape.

**Current state:** domain error statuses and response details are covered by route/conformance tests.

## Phase 7: In-memory service unit tests

- Keep service unit tests in `tests/unit/services/`; create a fresh `InMemoryStore` for each test.
- Call service methods directly and verify results, state changes, domain exceptions, and role/assignment rules.
- Cover user and food CRUD/error cases, goal upsert/access, plan conflicts/access, meal transitions/items, and provider-client assignments.
- Do not use PostgreSQL or mock repositories in these in-memory service unit tests.

**Exit check:** service business rules work without HTTP or a database connection.

## Phase 8: PostgreSQL repository, service, and route integration tests

1. Start PostgreSQL with `docker compose up -d` and wait for its health check.
2. Set `TEST_DATABASE_URL` to the dedicated disposable `app_db_test` database; never point integration tests at development `app_db`. For a host-running test process, use host port `54323`.
3. Keep the test database isolated. The session-scoped `test_database_url` fixture validates PostgreSQL and the exact database name; `database_engine` creates the `citext` extension and resets mapped tables. The function-scoped `database_session_factory` fixture truncates tables and resets identity sequences around each test.
4. Implement repositories and database services behind the same contracts as the in-memory services. Services own transaction/commit/rollback boundaries; repositories perform queries and `flush()`.
5. Add repository tests with `database_session_factory` and route integration tests with `database_client` / Starlette `TestClient`. Seed token-backed actors with persisted roles and IDs matching the test settings.
6. Run the existing suites:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest tests\integration -q
   ```

   The integration fixtures create/drop tables with `Base.metadata.create_all()` / `drop_all()`. The suite focuses on repository, service, and route behavior.

**Exit check:** the disposable PostgreSQL test database can be used by repository, service, and route integration tests.

## Phase 9: HTTP and OpenAPI conformance

The conformance suite uses the in-memory app through `TestClient`; PostgreSQL route behavior is covered separately in integration tests. Tests that override token/backend environment variables clear the cached settings before and after the app lifespan so each test gets its own configuration.

1. **Generated GET contract checks:** `test_openapi_get.py` loads the app's OpenAPI schema with Schemathesis, filters to GET operations, sends the admin bearer token, and checks generated responses. It excludes only the `allow_header_conformance` check because the filtered GET-only schema does not describe the other supported methods.
2. **Served OpenAPI document:** `test_openapi_spec.py` fetches `/openapi.json` over HTTP, validates the document with `openapi-spec-validator`'s `validate()`, then checks expected routes/methods, component/request/response fields, and documented status codes. Keep assertions tied to the served contract, not just a separately authored schema.
3. **Authentication and authorization:** `test_auth_security.py` checks missing, invalid, and wrong-scheme bearer credentials, `401`/`403` behavior, allowed roles, ownership and assignment boundaries, and admin/provider operations. Preserve the client's ability to update their own meal status.
4. **Request and path validation:** `test_request_validation.py` sends malformed or out-of-range values and checks `422` response details and error locations.
5. **Business rules and integrity:** `test_business_rules.py` uses otherwise valid request bodies to test domain-level `404`/`409` outcomes such as duplicate records/assignments, resource ownership, referenced-record deletion, active-plan conflicts, meal-plan boundaries, slot conflicts, and meal-state immutability. Keep these cases distinct from the 422 request-validation suite.
6. When the contract test exposes a mismatch, update the API response or its OpenAPI declaration at the source, then rerun the focused test and all conformance tests.

Run the suites and quality checks from PowerShell with the project environment:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit -q
.\.venv\Scripts\python.exe -m pytest tests\integration -q
.\.venv\Scripts\python.exe -m pytest tests\conformance -q
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
```

The last full test run completed with **136 passed**; the conformance suite completed with **75 passed**. Ruff check and format checks passed for `tests\conformance`. The test run reports existing Starlette/AnyIO deprecation warnings; they are not test failures.

**Exit check:** generated response checks, served OpenAPI validation, HTTP security/validation/domain negatives, and PostgreSQL integration tests pass.
