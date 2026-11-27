# Action plan: Diet Scheduler (Meal Planner) API

This version builds the in-memory backend first, so you have a working, testable API before Postgres exists. Each phase produces something you can test.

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
- A client can't have two overlapping active plans.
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
- [x] Don't touch Docker, Postgres, or Alembic yet. Nothing here needs them.

## Phase 2: Schemas and domain models

- [x] Pydantic schemas for each resource, with `Create`, `Update`, and `Response` variants, using `extra="forbid"` as in your library project.
- [x] Enums for `Role`, `MealType`, and `MealStatus`.
- [x] Validation in the schemas: non-negative macros, positive servings, `end_date >= start_date`.
- [ ] Plain domain objects for the in-memory store, matching the pattern in `in_memory_store.py`.
- [ ] Add examples to every schema field now, since they feed the Swagger docs.

## Phase 3: Service layer (memory first) and unit tests

- [ ] Abstract interfaces for each service: `UserService`, `FoodService`, `GoalService`, `PlanService`, `MealService`.
- [ ] In-memory implementations with the shared store and `RLock`.
- [ ] All business rules and ownership checks live here, raising domain exceptions: `MealSlotConflictError`, `PlanOverlapError`, `InvalidTransitionError`, `FutureMealError`, `ClientNotAssignedError`, `DuplicateEmailError`.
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
| Plans | `POST /meal-plans`, `GET /meal-plans`, `GET /meal-plans/{id}`, `PUT /meal-plans/{id}`, `DELETE /meal-plans/{id}` |
| Meals | `POST /meal-plans/{id}/meals`, `PATCH /meals/{id}/eaten`, `PATCH /meals/{id}/skipped` |
| Meal items | `POST/PUT/DELETE /meals/{id}/items` |
| Stretch | `GET /meal-plans/{id}/summary?date=...` (totals vs. goals, remaining protein) |

Add pagination and filtering (`?status=`, `?from=`, `?to=`) to list endpoints from the start. Wire the dependency provider in `dependencies.py` to pick the service based on `STORAGE_BACKEND`.

## Phase 6: Standardized errors

- [ ] One `ProblemDetails` schema (RFC 9457 style: `type`, `title`, `status`, `detail`, `instance`).
- [ ] Exception handlers for each domain exception, plus overrides for `RequestValidationError` (422) and `HTTPException`.
- [ ] Reference the error schema in every route's `responses={...}` so the OpenAPI spec is truthful, including `401`, `403`, `404`, `409`, and `422`.

## Phase 7: Integration and negative tests (memory backend)

- [ ] Fixtures: `anon_client`, `client_user`, `provider_user`, `other_provider_user`, `admin_user`.
- [ ] A parametrized negative-test table:

| Case | Expected |
| --- | --- |
| No token, expired token, tampered token | `401` |
| Client calls a provider-only endpoint | `403` |
| Provider accesses an unassigned client's plan | `404` |
| Client accesses another client's plan | `404` |
| Duplicate meal slot | `409` |
| Overlapping plans | `409` |
| Marking an eaten meal as skipped | `409` |
| Marking a future meal as eaten | `409` (or `422`, pick one) |
| Missing field, wrong type, extra field | `422` |
| Nonexistent ID | `404` |

- [ ] Assert on the error body shape too, not just the status code.

## Phase 8: Database layer

Only start this once the memory-backed API works end to end.

- [ ] Docker Compose for Postgres, `scripts/setup_database.sql` (extensions and test database), and Alembic.
- [ ] SQLAlchemy models, repositories, and `Database*Service` classes behind the same interfaces.
- [ ] The first migration includes the constraints: `UNIQUE (plan_id, meal_date, meal_type)`, `CHECK` constraints on macros and servings, and foreign keys. Store timestamps as UTC.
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