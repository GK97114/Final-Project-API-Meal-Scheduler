# Final Project Diet Scheduler API - Reflections

## Client-Server Architecture Reflection

*"Describe your project's client and server components and how they communicate."*

This project is a backend API; it does not include a separate frontend. FastAPI serves the endpoints and provides Swagger UI at `/docs` for exploring and testing them. Other clients can also call the API over HTTP. The app can use either a process-local in-memory store or PostgreSQL, which can run in a Docker container.

*"Explain what would need to change on one side if you swapped out the other, and whether your design makes that easy or hard."*

There is currently no frontend to swap out. If I add or replace one, it can communicate with the backend over the existing HTTP API; the backend would not need to change as long as the API contract stays the same. I took this class out of order, and the project requirements do not call for a frontend, so I am keeping the project backend-only.

*"Identify one place where your client and server are more tightly coupled than they should be."*

There is no separate frontend in this project, so I cannot point to an actual frontend-backend coupling. The closest example is Swagger UI: FastAPI serves it at `/docs` and generates it from the API routes, but the API does not depend on the UI. This is convenient for development, and it could be disabled or hosted separately if needed.

## Service Decomposition

*"Describe how your backend is broken into services/modules/layers and why you drew the boundaries where you did."*

In terms of design pattern, this is a modular monolith: one FastAPI application organized into feature modules and technical layers. The modules are not independent applications; they work together through service contracts and dependencies.

The main layers are routers, schemas, authentication and dependencies, services, repositories, and models:
1. FastAPI receives the HTTP request and matches it to a route.
2. FastAPI validates the path, query parameters, and request body against the schemas, and resolves dependencies such as authentication and the service.
3. The router calls the service with the validated data and authenticated actor. It also translates domain errors into HTTP errors.
4. The service applies business rules and uses either database repositories or the in-memory store to read or change data.
5. The result returns through the router, and FastAPI serializes it using the response schema before sending the HTTP response to the client.

*Identify one responsibility that could live in a different module, and explain your reasoning either way.*

The modules are fairly cohesive in their design, and I do not see an obvious responsibility that needs to be moved or split.

One boundary I could sharpen if the app grows is the separation between domain models and persistence models. Both the in-memory and database service implementations currently use the same SQLAlchemy-mapped models. This is convenient at the current scale, but it ties the business logic to persistence-specific models. A larger system could introduce backend-independent domain models and map them to database models in the persistence layer. The in-memory implementation could store those domain models directly. This would add complexity, so it is not necessary for the current project.

## State Management: Stateful vs Stateless API Design

*"Explain which parts of your API are stateless and how each request carries what it needs."*

The API is stateless with respect to client sessions: each request carries its own inputs and authentication rather than relying on a previous request's session. This does not mean the app has no data state; it stores resources in memory or PostgreSQL. The route handlers are synchronous. The app's startup/shutdown lifespan in `main.py` is `async`, so statelessness and asynchronous execution are separate concerns.

As for how each request carries what it needs:
- The HTTP method and URL say what action and resource are involved.
- Path or query parameters identify a particular resource or filter results.
- The JSON body carries data for create and update operations.
- Headers carry metadata. Protected endpoints use an `Authorization: Bearer <token>` header to identify the caller; `/health` is public.

*"Identify anywhere your system maintains state and the tradeoff you made."*

The app maintains resource state in either a process-local in-memory store or PostgreSQL, depending on the selected storage mode. In-memory data is lost when the process stops and is not shared between app instances. With PostgreSQL, multiple API instances could use the same database, and consecutive requests could go to different instances because the API does not rely on server-side client sessions. This requires all instances to use the same database and configuration. The tradeoff is that in-memory storage is simple for development and testing, while PostgreSQL provides persistent, shared data with additional setup and maintenance.

## REST API & Resource Design

*"List your core resources and the naming/URL structure you chose."*

| Resource | URL patterns |
| --- | --- |
| Users | `/users`, `/users/{user_id}` |
| Foods | `/foods`, `/foods/{food_id}` |
| Meal plans | `/meal-plans`, `/meal-plans/{meal_plan_id}` |
| Planned meals | `/meals`, `/meals/{meal_id}`, created under `/meal-plans/{meal_plan_id}/meals` |
| Meal items | `/meals/{meal_id}/items`, `/meals/{meal_id}/items/{item_id}` |
| Nutrition goals | `/clients/{client_id}/goals` |
| Provider-client assignments | `/providers/{provider_id}/clients` |

The URLs generally use plural resource names, with an ID for an individual resource. Nested paths show relationships, such as meal items belonging to a meal. Multiword names use hyphens, as in `/meal-plans`. The `/health` endpoint is operational rather than a core resource. Meals also have `PATCH` endpoints at `/meals/{meal_id}/eaten` and `/meals/{meal_id}/skipped` to change their status.

*"Identify one resource you'd redesign and why."*

There is no real obvious core resource that needs a redesign, as all the resources are fairly cohesive already in what they set out to do in terms of buisness logic already.

The only real resource refactoring that could be done would be making the URL nesting styles more consistent, though this threatens to make URLs longer as a tradeoff.

*"Explain how your design supports the operations your client needs."*

These routes are designed to help a user prep a meal plan based on a provider's discretion.
- Users are the users handled by providers and can their own profile, plans, meals, and goal; they can also read the shared food catalog and mark their own meals as eaten or skipped
- Providers have clients assigned to them; they can read and manage their clients plans, meals, meal items, and goals, and manage the shared food catalog

The idea is to use a third-party person to help a user on a mela plan to reach a specific goal, giving them extra accountability, as opposed to a more self-guided dieting meal scheduling app.

The food and meal schemas also capture nutrition values needed for goals, so there is more than just pure scheduling designed into the application itself. Goals rely on protien and calorie goals, which are supported by the food catalog that is manged by providers.

Admins are in charge of assigning providers, but have access to the entire application for other matienence needs as well.

*"Note any departure from REST conventions and why it was the right call."*

There is really only one instance of departing from standard REST conventions, and that would be in the `meals.py` router in that a `PATCH` operation for checking if a meal was `eaten` or `skipped` instead of a big `PATCH` operation with a status field. This was made to make the transaction explicet in what it sought out to do: it only allows the user to change the status of a meal, since they own the authority of wether they ate or skipped a meal or not. An admin can obviously edit it themselves, but a check is set in place in the meals database service.

## HTTP Methods, CRUD & Response Designs

*"Map your CRUD operations to HTTP methods, noting departures from the typical mapping."*

The API generally uses `POST` to create, `GET` to read, `PUT` to update, and `DELETE` to remove resources. Some resources do not expose every CRUD operation, and a few use a less typical mapping:

| Resource | Create | Read | Update | Delete | Notes |
| --- | --- | --- | --- | --- | --- |
| Users | `POST /users` | `GET /users`, `GET /users/{user_id}` | `PUT /users/{user_id}` | `DELETE /users/{user_id}` | Standard CRUD mapping. |
| Foods | `POST /foods` | `GET /foods`, `GET /foods/{food_id}` | `PUT /foods/{food_id}` | `DELETE /foods/{food_id}` | Standard CRUD mapping. |
| Meal plans | `POST /meal-plans` | `GET /meal-plans`, `GET /meal-plans/{meal_plan_id}` | `PUT /meal-plans/{meal_plan_id}` | `DELETE /meal-plans/{meal_plan_id}` | A plan can only be deleted when it has no scheduled meals. |
| Planned meals | `POST /meal-plans/{meal_plan_id}/meals` | `GET /meals` (optionally filtered by `meal_plan_id`), `GET /meals/{meal_id}` | `PATCH /meals/{meal_id}/eaten`, `PATCH /meals/{meal_id}/skipped` | `DELETE /meals/{meal_id}` | There is no general update operation; the `PATCH` routes make the allowed status changes explicit. |
| Meal items | `POST /meals/{meal_id}/items` | No dedicated read endpoint | `PUT /meals/{meal_id}/items/{item_id}` | `DELETE /meals/{meal_id}/items/{item_id}` | Items can be managed through their parent meal, but are not included in the meal response. |
| Nutrition goals | `PUT /clients/{client_id}/goals` | `GET /clients/{client_id}/goals` | `PUT /clients/{client_id}/goals` | No delete endpoint | `PUT` creates the client's goal if absent or replaces it if present, using the client's URL as the known resource location. |
| Provider-client assignments | `POST /providers/{provider_id}/clients` | `GET /providers/{provider_id}/clients` | No update endpoint | No delete endpoint | `POST` creates the provider-client relationship; the current API supports listing and assigning, but not changing or removing an assignment. |

The main departures from a complete, typical CRUD mapping are the explicit meal-status `PATCH` operations, the goal `PUT` that can create or replace, and resources that do not have every CRUD operation. These choices keep meal status transitions constrained, give each client's goal a stable URL, and reflect the operations currently supported by the app.

*"Explain how your API distinguishes categories of success/failure (not a status-code list)."*

The API distinguishes success by the outcome: reads and succesfful mutable actions return the relevant resooure, while a delete returns no content.

Failures are grouped by the cause:
- Authentication problems mean the caller could not be identified
- Authorization failures means the caller lacks permission
- Invalid input is reported with field-level validation details
- Missing resources is reported as unavailable
- A conflict means the request is valid but cannot be completed because of the resources current state or constraints

Each error response include a descriptivie detail so the client can decide what to do next after an error occurs.

*"Identify one operation where getting this right (or wrong, then fixed) changed client behavior."*

`PATCH /meals/{meal_id}/eaten` is a good example for this, as it only succeeds on the following conditions:
- Caller is the client that owns the plan
- The meal is still planned
- The meal is not in the future

The API reports a conflcit rather than implying the meal was recorded: this means the meal can only be confirmed successful when the transition is allowed, otherwise it explains that the meal can't be marked eaten yet.

## API Specification & Documentation

*"Describe how your API is documented and whether it's generated or maintained separately."*

*"Include a screenshot/excerpt of a part of your spec you're proud of, and explain its value."*

*"Identify any gap between docs and actual behavior, and how you'd close it."*

## Synchronous vs. Asynchronous API Design

*"Identify one sync and one async (or should-be-async) endpoint, and your reasoning."*

*"Explain what would break if this choice were reversed."*

*"If everything is synchronous, explain what feature would force async."*

## API Testing & Conformance

*"Describe your testing strategy: unit vs. integration, and why."*

*"Explain how you verified conformance to your documented contract, not just manual "it works.""*

*"Identify one bug your tests caught, or a known gap in coverage."*

## Real-World Grounding & Lessons Learned

*"Connect one design decision to a real production concern (security, versioning, backwards compatibility, rate limiting, scaling)."*

*"Reflect on what you'd do differently rebuilding the API layer today."*

*"State where you used AI tools, and confirm you can defend every decision above without AI help."*