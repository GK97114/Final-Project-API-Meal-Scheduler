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



## State Management: Stateful vs Stateless API Design

## REST API & Resource Design

## HTTP Methods, CRUD & Response Designs

## API Sepcificiation & Decumentation

## Synchronous vs. Asynchronous API Design

## API Testing & Conformance

## Real-World Grounding & Lessons Learned