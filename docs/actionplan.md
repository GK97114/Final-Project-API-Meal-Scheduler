# Action plan: Diet Scheduler (Meal Planner) API

The API, both storage backends, repositories, routers, and test suites are implemented. The latest full local test run passed **136 tests**; Ruff checks passed for the conformance suite. Database tests use the disposable PostgreSQL `app_db_test` database and create tables from SQLAlchemy metadata. Alembic migrations are not configured or tested yet, and the API has not yet been manually verified against both backends as a running server.

**Remaining delivery work:** configure and test Alembic migrations, add the database-only meal-slot concurrency test, decide whether to adopt a shared Problem Details response format, manually smoke-test both backend modes, and finish seed/CI/documentation work.

**Storage architecture**
- Use SQLAlchemy-mapped classes as the canonical resource models for both backends. The in-memory backend creates and stores these objects without opening a SQLAlchemy session or connecting to PostgreSQL.
- Keep Pydantic schemas separate; they define and validate the HTTP request and response shapes.
- The in-memory store is a real development and testing backend, not a temporary bootstrap. Create one store per app instance and share it across the memory-backed services.
- In-memory services must enforce business rules themselves. Database constraints and SQLAlchemy column defaults do not automatically run just because a mapped object is placed in a Python collection.
- Authentication uses local static bearer tokens mapped to seeded test users with persisted roles. Password login, password hashes, JWTs, and token issuance are out of scope.

## Phase 0: Design first (before any code)

Put this in `docs/design.md`. It becomes your test plan.

**Roles**
- `admin`: manages users and can see everything.
- `provider` (dietitian): manages the food catalog, sets goals, and builds plans for their assigned clients.
- `client`: views their own plan, logs meals as eaten or skipped, and views their own progress.

**Resources**
- `users`
- `provider_clients` (the assignment linking a provider to a client)
- `foods` (calories, protein, carbs, fat per serving)
- `nutrition_goals` (daily calorie and protein targets per client)
- `meal_plans` (client, start date, end date)
- `planned_meals` (plan, date, meal type, status)
- `planned_meal_items` (meal, food, servings)

**Meal states:** `planned → eaten` and `planned → skipped`. Both are terminal. Anything else returns `409`.

**Business rules**
- One meal per type per day per plan (breakfast, lunch, dinner, snack).
- Meal dates must fall inside the plan's date range.
- A client can have at most one active meal plan at a time; creating or updating another plan to active while one is already active returns `409`. Plans are inactive by default.
- A meal plan cannot be deleted while it contains planned meals. Deleting a planned meal cascades to its planned meal items.
- Servings must be greater than zero.
- A meal can't be marked `eaten` if its date is in the future.
- Items on an `eaten` or `skipped` meal can't be edited.
- A provider can only act on clients assigned to them.

**Why the two roles differ:** this is what lets you practice both kinds of authorization.

| Action | Client | Provider | Admin |
| --- | --- | --- | --- |
| Create or edit foods in the shared catalog | No | Yes | Yes |
| Create personal foods (visible only to the owner) | Yes | Yes | Yes |
| Set a client's nutrition goals | No | Assigned clients only | Yes |
| Create or edit a meal plan | No | Assigned clients only | Yes |
| View a plan | Own only | Assigned clients only | All |
| Mark a meal eaten or skipped | Own only | No | Yes |
| View progress summary | Own only | Assigned clients only | All |
| Assign a client to a provider | No | No | Yes |

- **Role-based checks (RBAC):** "Is this user a provider?" Handled by `require_role(...)` dependencies.
- **Relationship and ownership checks:** "Is this client assigned to this provider?" and "Does this plan belong to this client?" Handled in the service layer.

**Status code policy (decide now and stay consistent):**
- Wrong role gives `403`.
- Right role but not your resource (an unassigned client, someone else's plan) gives `404`, so existence isn't leaked.
- In the test-token authentication mode, a missing or unrecognized token gives `401`. These static tokens do not expire.

**Error catalog:** list every error `type`, status code, and trigger. You'll test against this list later.

## Phase 1: Project skeleton and backend configuration

- [x] Your folder structure is already in place. Make sure every package has an `__init__.py`.
- [x] Install dependencies and configure `.env` with `STORAGE_BACKEND=memory` for in-memory runs; configure a separate database URL for PostgreSQL.
- [x] Configure local-only test bearer tokens for the client, provider, and admin roles. JWT signing settings are not needed for this assignment's test-token approach.
- [x] Set up `pytest.ini` with `unit`, `integration`, and `conformance` markers.
- [x] Set up `ruff` and optionally `mypy`.
- [x] SQLAlchemy-mapped classes can be defined without a database connection. Start PostgreSQL for database integration tests in Phase 7; defer running the API server against either backend until Phase 10.

## Phase 2: Schemas and shared mapped models

- [x] Pydantic schemas for each resource, with `Create`, `Update`, and `Response` variants, using `extra="forbid"` as in your library project.
- [x] Define `app/models/base.py` with SQLAlchemy's `DeclarativeBase`, then define one mapped model for each resource: `User`, `ProviderClient`, `Food`, `NutritionGoal`, `MealPlan`, `PlannedMeal`, and `PlannedMealItem`.
- [x] Use these mapped model classes as the objects held by both the in-memory store and, later, the PostgreSQL backend; do not create a second set of domain classes.
- [x] Keep ORM models separate from Pydantic schemas. ORM models describe the shared data objects; Pydantic schemas validate and serialize API data.
- [x] Enums for `Role`, `MealType`, and `MealStatus`.
- [x] Validation in the schemas: non-negative macros, positive servings, `end_date >= start_date`.
- [x] Add examples to every schema field now, since they feed the Swagger docs.
- [x] Keep user records limited to email, name, and role for this assignment; do not model or collect passwords when authentication is static test tokens only.

## Phase 3: Service layer (memory first) and unit tests

- [x] Abstract interfaces for each service: `UserService`, `FoodService`, `GoalService`, `MealPlanService`, `PlannedMealService`.
- [x] Add `app/in_memory_store.py` to hold collections of the mapped model instances and protect mutations with an `RLock`.
- [x] Create one `InMemoryStore` per application instance and inject that same store into all memory-backed services so related resources can reference one another. Do not rely on a global/class-level singleton.
- [x] Make the store directly constructible in unit tests; create a fresh store per test to avoid state leaking between tests.
- [x] Implement memory-backed services against the shared store. Assign IDs and timestamps explicitly where needed, and enforce business rules in service logic because database constraints/defaults do not run in memory mode.
- [x] All business rules and ownership checks live here, raising domain exceptions such as `FoodInUseError`, `DuplicateUserError`, `UserInUseError`, `MealSlotConflictError`, `ActiveMealPlanConflictError`, `MealPlanNotEmptyError`, `MealPlanDateConflictError`, `InvalidTransitionError`, `FutureMealError`, and `ClientNotAssignedError`.
- [x] Unit tests as you go, covering each rule, each valid and invalid transition, and each permission case at the service level.
- [x] Services receive the acting user as a parameter, so authorization can be tested without HTTP.

## Phase 4: Authentication and authorization

**Scope for this assignment:** demonstrate route protection by role, not production user authentication. Use a small set of static bearer tokens configured locally (one each for client, provider, and admin) and map each accepted token to a corresponding seeded test user. Keep these values out of source control and use them only for local development and tests. They are not real credentials and must not be used in production.

**Test-token identification (not account login):**
- [x] Resolve a supplied bearer token to a configured seeded test user ID and the existing `Role` (`client`, `provider`, or `admin`).
- [x] Return `401` for a missing or unrecognized bearer token or a token mapped to a missing user. Static test tokens have no expiration, refresh, password verification, or registration flow.
- [x] Use FastAPI's HTTP Bearer security dependency so Swagger can submit a test token through its Authorize button. No OAuth2 password token endpoint is required.
- [x] Do not add `POST /auth/register`, `POST /auth/token`, password fields/hashing/login, JWT creation/validation, refresh tokens, or account lifecycle as part of this assignment's auth scope. These would be a separate future extension.

**Authorization (what may you do):**
- [x] Add reusable role dependencies for admin-only, provider-only, and provider-or-admin routes; return `403` when an authenticated test actor lacks the required role.
- [x] Keep resource ownership and provider/client assignment checks in the service layer; preserve the planned `404` behavior for another user's or an unassigned client's resources.
- [x] Test missing and unrecognized tokens (`401`), insufficient roles (`403`), and ownership/assignment denials (`404`). Do not write password/JWT/expiry tests for this test-token approach.

## Phase 5: Endpoint contracts (implement after database services)

The endpoint list is the implemented API contract. Repositories, both service backends, and router handlers use shared service interfaces so business rules remain consistent across storage backends.

| Area | Endpoints |
| --- | --- |
| Auth | `GET /users/me` (optional identity/demo route; uses a configured test bearer token, with no registration or token-issuance endpoint) |
| Assignments | `POST /providers/{id}/clients` (admin), `GET /providers/{id}/clients` |
| Foods | CRUD `/foods` with `?q=` search and pagination |
| Goals | `GET/PUT /clients/{id}/goals` |
| Plans | `POST /meal-plans`, `GET /meal-plans`, `GET /meal-plans/{id}`, `PUT /meal-plans/{id}` (including `is_active`), `DELETE /meal-plans/{id}` |
| Meals | `POST /meal-plans/{id}/meals`, `PATCH /meals/{id}/eaten`, `PATCH /meals/{id}/skipped` |
| Meal items | `POST/PUT/DELETE /meals/{id}/items` |
| Stretch | `GET /meal-plans/{id}/summary?date=...` (totals vs. goals, remaining protein) |

Backend selection and router wiring are implemented at application startup. In memory mode, one store is shared across memory services; in database mode, database infrastructure and database services are created. Changing `STORAGE_BACKEND` requires restarting the app and does not copy data between backends. Confirm pagination/filtering behavior against the implemented routes before treating every proposed query option as part of the final contract.

## Phase 6: Standardized errors

- [x] Domain exceptions are translated to the API's expected HTTP error statuses and exercised through route/conformance tests.
- [ ] Adopt one `ProblemDetails` schema (RFC 9457 style: `type`, `title`, `status`, `detail`, `instance`) if that is still a project requirement; current tests use the API's existing error response shape.
- [ ] If adopting `ProblemDetails`, add handlers for domain exceptions, `RequestValidationError` (422), and `HTTPException`, then reference the schema in route `responses={...}` for `401`, `403`, `404`, `409`, and `422`.

## Phase 7: Repositories, database services, and tests

- [x] Configure the SQLAlchemy engine/session factory and database URL; create one session factory per application instance.
- [x] Add repositories around the shared mapped models. Repositories perform queries and flushes; database services own transaction boundaries and translate persistence errors to domain exceptions.
- [x] Complete `DatabaseUserService`, `DatabaseFoodService`, `DatabaseGoalService`, `DatabaseMealPlanService`, and `DatabasePlannedMealService` behind the existing service interfaces. Add a provider-client service interface and implementations if assignment routes require it.
- [x] Unit-test in-memory service behavior and access rules against a fresh store per test.
- [x] Use Docker Compose and `scripts/setup_database.sql` to provide a dedicated `app_db_test` database with required extensions.
- [ ] Configure Alembic to import the shared `Base.metadata`; generate and review the initial migration. Do not rely on `Base.metadata.create_all()` as a replacement for migrations. Current integration fixtures create tables from metadata and do not validate migrations.
- [x] Run repository and database-service integration tests against `app_db_test`, covering constraints, foreign keys, rollback behavior, and transactions.
- [ ] **Concurrency test (database only):** two simultaneous requests for the same meal slot, and exactly one succeeds.

## Phase 8: Router completion and API tests

- [x] Update static-token dependencies to resolve configured seeded test users and their canonical `Role`; missing/unknown tokens or missing seeded actors return `401`.
- [x] Complete service-backed router handlers for users, foods, goals, plans, meals/items, and provider-client assignments. Pass the persisted authenticated user to services that enforce ownership and provider assignment.
- [x] Wire routers and backend-specific services in the FastAPI lifespan. Keep one shared in-memory store per app instance and one database session factory per database app instance.
- [x] Add route integration tests using `TestClient` against the database backend and in-process conformance tests using the in-memory backend. These do not require a separately launched API server.
- [x] Exercise authentication, role, ownership, assignment, missing-resource, request-validation, and business-rule cases through HTTP.
- [x] Assert relevant response status codes and error details, not just successful return values.
- [x] Cover negative API cases including:

| Case | Expected |
| --- | --- |
| No token, unrecognized token, or token mapped to missing user | `401` |
| Client calls a provider-only endpoint | `403` |
| Provider accesses an unassigned client's plan | `404` |
| Client accesses another client's plan | `404` |
| Duplicate meal slot | `409` |
| Activating a second plan for one client | `409` |
| Marking an eaten meal as skipped | `409` |
| Marking a future meal as eaten | `409` |
| Missing field, wrong type, extra field | `422` |
| Nonexistent ID | `404` |

- [ ] Assert on the error body shape too, not just the status code.

## Phase 9: Conformance tests

- [x] Run Schemathesis-generated GET requests from the served OpenAPI schema using the in-memory app and admin bearer token. The GET-filtered schema excludes Schemathesis's `Allow` header check because filtering out other methods makes that check misleading.
- [x] Fetch `/openapi.json` through the test client; validate it with `openapi-spec-validator` and assert expected operations, methods, schema fields, and response codes.
- [x] Add HTTP conformance suites for authentication/authorization, request/path validation (422), and business rules/data integrity (404/409). Business-rule cases use valid request shapes to avoid duplicating request-validation cases.
- [ ] If Problem Details is adopted, verify all error responses match its schema.

## Phase 10: Run the API against both backends

- [ ] After migration work is complete, start the API with `STORAGE_BACKEND=memory` and manually verify the Swagger workflow.
- [ ] Start Docker PostgreSQL, apply Alembic migrations, then run the API with `STORAGE_BACKEND=database` and manually verify the same routes and role restrictions. The current database startup uses `Base.metadata.create_all()`; this is not migration verification.
- [ ] Confirm switching backends requires restart and does not copy data between them.

## Phase 11: Polish and delivery

- [ ] Summaries and descriptions on every route.
- [ ] Complete the README setup, run, test, database/migration commands, and auth walkthrough for Swagger.
- [ ] A seed script that creates an admin, a provider, two clients, foods, and a sample plan.
- [ ] A CI workflow running lint, unit, integration (with a Postgres service), and conformance tests.

## Suggested time

| Phase | Rough effort |
| --- | --- |
| 0 Design | 2-3 hrs |
| 1-2 Skeleton, schemas | 3-4 hrs |
| 3 Services and unit tests | 7-9 hrs |
| 4 Auth | 2-3 hrs |
| 5-6 Endpoint contracts and errors | 3-4 hrs |
| 7 Repositories, database services, and tests | 8-12 hrs |
| 8 Router completion and API tests | 5-7 hrs |
| 9-11 Conformance, server verification, and polish | 5-7 hrs |

That's roughly 33-45 hours. If time is short, cut the stretch summary endpoint first, then the database-backed concurrency test. Keep the role permission matrix, negative tests, and error standardization, since those best demonstrate your target skills.