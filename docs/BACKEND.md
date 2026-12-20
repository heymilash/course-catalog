# Backend study guide

The backend is in `api/`; the earlier API repository was copied as the starting point without importing its Git history. It uses FastAPI, Pydantic, SQLAlchemy, PostgreSQL/psycopg, Alembic and Strawberry GraphQL. Python dependencies are pinned in `requirements.txt`. The backend is responsible for validation, authorization and persistence even when the frontend already validates a form.

## Main modules

- `main.py` defines the application, middleware, health check, REST routes and router registration. `schemas.py` validates request and response structures; `problem.py` turns handled REST errors into Problem Details.
- `models.py` defines the ORM entities; `db.py` configures sessions. `services.py` contains shared operations and rate limiting. Check both REST and GraphQL paths when changing a business rule: the service-layer requirement still needs a complete audit.
- `auth.py` handles registration and login; `security.py` validates bearer tokens, role/owner access and password-related behavior. Registration creates the student and account in one transaction. Login has a generic failure and a rate limit.
- `graphql_api.py` defines GraphQL queries/mutations and batching for enrollment/progress. `counter.py` helps measure SQL queries. The local runner measured six queries for one and for five enrollments; that is a measured scenario, not proof for every query.
- `lessons.py` implements lesson management, protected raw video upload, streaming/ranges and completion. Files are stored outside the database; UUID filenames and size/signature checks limit unsafe input. Cleanup and failure cases need continued verification.
- `realtime.py` issues single-use short-lived tickets, checks WebSocket origin and connections, and publishes committed public-counter events. `ai_routes.py`, `ai_service.py` and `reindex.py` implement AI endpoints, mock/live adapters and embeddings. `favorites.py`, `tags.py` and `similar.py` cover proposed extra features.
- `bootstrap.py`, `seed_demo.py` and `start.sh` prepare the administrator, development dataset and startup migrations. `alembic/versions/` records schema changes. Development demo users must not be used in production.

## How an operation travels

A client request enters a FastAPI route, Pydantic parses input, authentication and ownership checks run, and the relevant service and SQLAlchemy session read or change PostgreSQL. On success the transaction is committed and the route returns a structured response; eligible counter changes can then be broadcast. REST errors use `application/problem+json`; GraphQL has its own error envelope. Uploads and streaming also involve persistent video storage.

Run `python check_all.py` from the repository root against the local development stack; the latest tested snapshot passed 160 checks twice. 11 separate tests passed. These results do not replace the complete official access and failure matrix, CI or production tests.
