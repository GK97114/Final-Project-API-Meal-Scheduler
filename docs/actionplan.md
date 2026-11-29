# Action plan: Diet Scheduler (Meal Planner) API

This version builds the in-memory backend first, so you have a working, testable API before Postgres exists. Each phase produces something you can test.

**Storage architecture**
- Use SQLAlchemy-mapped classes as the canonical resource models for both backends. The in-memory backend creates and stores these objects without opening a SQLAlchemy session or connecting to PostgreSQL.
- Keep Pydantic schemas separate; they define and validate the HTTP request and response shapes.
- The in-memory store is a real development and testing backend, not a temporary bootstrap. Create one store per app instance and share it across the memory-backed services.
- In-memory services must enforce business rules themselves. Database constraints and SQLAlchemy column defaults do not automatically run just because a mapped object is placed in a Python collection.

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
- Missing, expired, or invalid token gives `401`.

**Error catalog:** list every error `type`, status code, and trigger. You'll test against this list later.

## Phase 1: Project skeleton (memory mode)

- [x] Your folder structure is already in place. Make sure every package has an `__init__.py`.
- [x] Install dependencies, create `.env` with `STORAGE_BACKEND=memory`, and add `SECRET_KEY`, `JWT_ALGORITHM`, and `ACCESS_TOKEN_EXPIRE_MINUTES`.
- [x] Set up `pytest.ini` with `unit`, `integration`, and `conformance` markers.
- [x] Set up `ruff` and optionally `mypy`.
- [x] Don't start Docker/Postgres connections or Alembic migrations yet. SQLAlchemy-mapped classes can be defined without a database connection.

## Phase 2: Schemas and shared mapped models

- [x] Pydantic schemas for each resource, with `Create`, `Update`, and `Response` variants, using `extra="forbid"` as in your library project.
- [x] Define `app/models/base.py` with SQLAlchemy's `DeclarativeBase`, then define one mapped model for each resource: `User`, `ProviderClient`, `Food`, `NutritionGoal`, `MealPlan`, `PlannedMeal`, and `PlannedMealItem`.
- [x] Use these mapped model classes as the objects held by both the in-memory store and, later, the PostgreSQL backend; do not create a second set of domain classes.
- [x] Keep ORM models separate from Pydantic schemas. ORM models describe the shared data objects; Pydantic schemas validate and serialize API data.
- [x] Enums for `Role`, `MealType`, and `MealStatus`.
- [x] Validation in the schemas: non-negative macros, positive servings, `end_date >= start_date`.
- [x] Add examples to every schema field now, since they feed the Swagger docs.

## Phase 3: Service layer (memory first) and unit tests

- [ ] Abstract interfaces for each service: `UserService`, `FoodService`, `GoalService`, `MealPlanService`, `PlannedMealService`.
- [x] Add `app/database/in_memory_store.py` to hold collections of the mapped model instances and protect mutations with an `RLock`.
- [ ] Create one `InMemoryStore` per application instance and inject that same store into all memory-backed services so related resources can reference one another. Do not rely on a global/class-level singleton.
- [ ] Make the store directly constructible in unit tests; create a fresh store per test to avoid state leaking between tests.
- [ ] Implement memory-backed services against the shared store. Assign IDs and timestamps explicitly where needed, and enforce business rules in service logic because database constraints/defaults do not run in memory mode.
- [ ] All business rules and ownership checks live here, raising domain exceptions such as `FoodInUseError`, `DuplicateUserError`, `UserInUseError`, `MealSlotConflictError`, `ActiveMealPlanConflictError`, `MealPlanNotEmptyError`, `MealPlanDateConflictError`, `InvalidTransitionError`, `FutureMealError`, and `ClientNotAssignedError`.
- [ ] Unit tests as you go, covering each rule, each valid and invalid transition, and each permission case at the service level.
- [ ] Services receive the acting user as a parameter, so authorization can be tested without HTTP.

## Phase 4: Authentication and authorization

**Authentication (who are you):**
- [ ] `POST /auth/register` and `POST /auth/token` (OAuth2 password flow, so Swagger's Authorize button works).
- [ ] Password hashing with argon2.
- [ ] JWTs with short expiry, containing the user ID and role.
- [ ] `get_current_user` dependency returning `401` for missing, expired, malformed, or tampered tokens.
- [ ] Registration should not allow self-assigning `admin` or `provider`. Decide how providers get created (an admin endpoint or a seed script).

**Authorization (what may you do):**
- [ ] `require_role("provider", "admin")` dependency for role checks.
- [ ] Relationship checks in services (`provider_can_access_client`).
- [ ] Unit tests for the auth module: hashing, token creation, expiry, and tampering.

## Phase 5: Endpoints

| Area | Endpoints |
| --- | --- |
| Auth | `POST /auth/register`, `POST /auth/token`, `GET /users/me` |
| Assignments | `POST /providers/{id}/clients` (admin), `GET /providers/{id}/clients` |
| Foods | CRUD `/foods` with `?q=` search and pagination |
| Goals | `GET/PUT /clients/{id}/goals` |
| Plans | `POST /meal-plans`, `GET /meal-plans`, `GET /meal-plans/{id}`, `PUT /meal-plans/{id}` (including `is_active`), `DELETE /meal-plans/{id}` |
| Meals | `POST /meal-plans/{id}/meals`, `PATCH /meals/{id}/eaten`, `PATCH /meals/{id}/skipped` |
| Meal items | `POST/PUT/DELETE /meals/{id}/items` |
| Stretch | `GET /meal-plans/{id}/summary?date=...` (totals vs. goals, remaining protein) |

Add pagination and filtering (`?status=`, `?from=`, `?to=`) to list endpoints from the start. At application startup, select the backend based on `STORAGE_BACKEND`: in memory mode, create one store and share it across the memory services; in database mode, construct the database services. Changing the setting requires restarting the app and does not copy data between backends.

## Phase 6: Standardized errors

- [ ] One `ProblemDetails` schema (RFC 9457 style: `type`, `title`, `status`, `detail`, `instance`).
- [ ] Exception handlers for each domain exception, plus overrides for `RequestValidationError` (422) and `HTTPException`.
- [ ] Reference the error schema in every route's `responses={...}` so the OpenAPI spec is truthful, including `401`, `403`, `404`, `409`, and `422`.

## Phase 7: Integration and negative tests (memory backend)

- [ ] Fixtures: `anon_client`, `client_user`, `provider_user`, `other_provider_user`, `admin_user`.
- [ ] Test services directly with fresh in-memory stores, and run API tests through a memory-backed app using the same store-sharing setup as application startup.
- [ ] A parametrized negative-test table:

| Case | Expected |
| --- | --- |
| No token, expired token, tampered token | `401` |
| Client calls a provider-only endpoint | `403` |
| Provider accesses an unassigned client's plan | `404` |
| Client accesses another client's plan | `404` |
| Duplicate meal slot | `409` |
| Activating a second plan for one client | `409` |
| Marking an eaten meal as skipped | `409` |
| Marking a future meal as eaten | `409` (or `422`, pick one) |
| Missing field, wrong type, extra field | `422` |
| Nonexistent ID | `404` |

- [ ] Assert on the error body shape too, not just the status code.

## Phase 8: PostgreSQL persistence and migrations

Only start PostgreSQL integration once the memory-backed API works end to end. Reuse the mapped model classes and `Base.metadata` created in Phase 2; do not define another set of SQLAlchemy models.

- [ ] Docker Compose for Postgres, `scripts/setup_database.sql` (extensions and test database), and Alembic.
- [ ] Configure the SQLAlchemy engine/session and database URL, then implement repositories and `Database*Service` classes behind the same service interfaces used by memory mode.
- [ ] Configure Alembic to import the shared `Base.metadata`; generate and review the initial migration.
- [ ] The migration includes the constraints: `UNIQUE (meal_plan_id, meal_date, meal_type)`, one-active-plan-per-client partial unique index, `CHECK` constraints on macros and servings, and foreign keys. Plan deletion is restricted while meals depend on it; deleting a meal cascades to its items. Store timestamps as UTC.
- [ ] Repository integration tests against `app_db_test`.
- [ ] Parametrize the router tests over both backends, and mark the database param as `integration`.
- [ ] **Concurrency test (database only):** two simultaneous requests for the same meal slot, and exactly one succeeds.

## Phase 9: Conformance tests

- [ ] Run Schemathesis against `/openapi.json` with an auth header, first on memory, then on the database.
- [ ] Fix every mismatch between spec and behavior. Typical findings are undocumented status codes and responses that don't match `response_model`.
- [ ] Add a check that every error response matches the `ProblemDetails` schema.

## Phase 10: Polish and delivery

- [ ] Summaries and descriptions on every route.
- [ ] A README covering setup, run, test commands, and an auth walkthrough for Swagger.
- [ ] A seed script that creates an admin, a provider, two clients, foods, and a sample plan.
- [ ] A CI workflow running lint, unit, integration (with a Postgres service), and conformance tests.

## Suggested time

| Phase | Rough effort |
| --- | --- |
| 0 Design | 2-3 hrs |
| 1-2 Skeleton, schemas | 3-4 hrs |
| 3 Services and unit tests | 7-9 hrs |
| 4 Auth | 4-5 hrs |
| 5-6 Endpoints and errors | 6-8 hrs |
| 7 Integration and negative tests | 4-5 hrs |
| 8 Database layer | 6-8 hrs |
| 9-10 Conformance and polish | 4-6 hrs |

That's roughly 35-48 hours. If time is short, cut the stretch summary endpoint first, then the database-backed concurrency test. Keep the two-role permission matrix, the negative tests, and the error standardization, since those best demonstrate your four target skills.

Want me to draft the full `design.md` next (permission matrix, state machine, and error catalog filled in)?