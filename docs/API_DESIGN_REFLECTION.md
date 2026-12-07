# Final Project Diet Scheduler API - Reflections

## Client-Server Architecture Reflection

*"Describe your project's client and server components and how they communicate."*

This project has only a backend server, with an in-memory data store (primarily for testing purposes) and Docker container PostgreSQL instance session factory. It does not have a frontend client, but it can use a Swagger UI to explore the app's API endpoints

*"Explain what would need to change on one side if you swapped out the other, and whether your design makes that easy or hard."*

There is no frontend to swap with, so this is an unequal exchange if performed with the current state of the project. Since I am not using this project for anything else, it will stay this way unless I truly make a front-end client to make this a real full-stack app.

The reason for this is that I took this class out of order, so it is not dependent on any other post-req class.

*"Identify one place where your client and server are more tightly coupled than they should be."*

While this app currently creates a `/docs` Swagger UI FastAPI endpoint by default, the app can run without it. It is built in, but optional in a sense. A real frontend implmentation would change this of course.

## Service Decomposition

*"Describe how your backend is broken into services/modules/layers and why you drew the boundaries where you did."*

In a design pattern sense, it would be a modular monolith: one FastAPI application organized into feature modules and technical layers. The boundary is still all one app, but the modules are distributed to be independent of eachother.

There are services, routers, repositores, schemas, and models:
1. HTTP request
2. Matches the route, then validatoes data and gets any dependencies
3. Calls the service layer to handle buisness rules, such as permissions and foriegn key relationships
4. Calls the repository/database layer (or in memory if in-memory is chosen for this layer)
5. Forms the response
6. Returns a proper HTTP response to the client

*Identify one responsibility that could live in a different module, and explain your reasoning either way.*

The services implemented are fairly cohesive in their design, and I would not really discern if any one module could be broken up or combined with another.

The only consideration of coupling could be argued for the services layer, since both the in-memory and Postgre Database service implementations rely on the same model. If the system was scaled up, there could be a serious consideration for more concrete domain models and database models, that way logic is not tied to either database operations or in-memory operations. What this means is that the current design relys on SQLalchemy-mapped models, a database/persistence side. So the sharpening would be making the model seperated to not rely on persistience specific models.

## State Management: Stateful vs Stateless API Design

*"Explain which parts of your API are stateless and how each request carries what it needs."*

*"Identify anywhere your system maintains state and the tradeoff you made."*

*"If none, explain what feature would force you to introduce state."*

## REST API & Resource Design

*"List your core resources and the naming/URL structure you chose."*

*"Identify one resource you'd redesign and why."*

*"Explain how your design supports the operations your client needs."*

*"Note any departure from REST conventions and why it was the right call."*

## HTTP Methods, CRUD & Response Designs

*"Map your CRUD operations to HTTP methods, noting departures from the typical mapping."*

*"Explain how your API distinguishes categories of success/failure (not a status-code list)."*

*"Identify one operation where getting this right (or wrong, then fixed) changed client behavior."*

## API Sepcificiation & Decumentation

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