## File structure

```text
.
|-- .env
|-- .env.example
|-- .gitignore
|-- README.md
|-- app
|   |-- auth
|   |-- config.py
|   |-- database
|   |-- dependencies.py
|   |-- exceptions.py
|   |-- main.py
|   |-- middleware
|   |-- models
|   |-- repositories
|   |-- routers
|   |-- schemas
|   `-- services
|-- scripts
|   `-- setup_database.sql
`-- tests
    |-- conftest.py
    |-- conformance
    |-- integration
    |   |-- repositories
    |   `-- routers
    `-- unit
        |-- auth
        |-- schemas
        `-- services
```