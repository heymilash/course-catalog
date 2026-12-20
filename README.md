# Course Catalog

[![CI](https://github.com/heymilash/course-catalog/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/heymilash/course-catalog/actions/workflows/ci.yml)

Course Catalog is a learning project for discovering courses, enrolling and tracking video-lesson progress. It combines Next.js, FastAPI, PostgreSQL, GraphQL, WebSocket updates and an AI assistant with a deterministic mock mode.

**Work in progress:** these instructions describe the local implementation branch. They apply to a clean clone only after this branch has been reviewed and merged into the shared repository. Public deployment, live AI, team contribution records and some acceptance requirements remain unverified; see [implementation progress](docs/IMPLEMENTATION_PROGRESS.md), the [current requirements table](docs/CURRENT_REQUIREMENTS.md) and the [baseline audit](docs/REQUIREMENTS.md).

## Start locally

After the team repository is updated, use Docker Compose v2 and run these three shell commands:

```sh
git clone https://github.com/heymilash/course-catalog.git && cd course-catalog
cp .env.example .env
docker compose up --build
```

Frontend: http://localhost:3000. API documentation in development: http://localhost:8000/docs. The first development startup generates local secrets in a named Docker volume, applies migrations and loads demo data. PostgreSQL is not published externally; database data, videos and local secrets use separate named volumes. Configuration values in `.env` may be overridden locally; do not commit real keys, passwords, tokens or `.env`.

The local administrator is `admin@example.test`. Its password is created locally on first startup; retrieve it **only locally** using the command below, and do not share the output. Demo student accounts are disabled by default; set `SEED_DEMO_USERS=true` only if you deliberately want to recreate them.

```sh
docker compose exec api cat /run/catalog-secrets/admin_password
```

For production, set the required secrets and administrator details in the platform environment; use a clean production database, HTTPS and persistent storage. The development demo users must not be deployed. A public deployment address is not yet available.

## Verify

With the development stack running, install Python packages `httpx` and `websockets`, then run:

```sh
python check_all.py
```

The script creates uniquely named test data and retrieves local development administrator credentials from the running Compose container when they are not provided in the environment. For a remote development stack, set `API_URL`, `WEB_URL`, `ADMIN_EMAIL` and `ADMIN_PASSWORD` in the environment. Set `MAX_VIDEO_MB` to the same value as the API. It prints each result and exits nonzero if any check fails or fewer than 50 run. It must not be run against production. The separate `api/tests/` suite includes tests that require an explicitly designated disposable PostgreSQL database.

The latest tested local stack passed 160 of 160 checks twice, including after a container restart; rerun on the exact revision submitted. The GitHub Actions workflow and badge are present, but no GitHub run has been verified. Add a public deployment URL after it exists.

See [architecture](docs/ARCHITECTURE.md), [proposal](docs/PROPOSAL.md), [demonstration script](docs/DEMO.md), [AI use](docs/AI_USE.md), [team](docs/TEAM.md), and the [Russian team guide](docs/TEAM_GUIDE_RU.md).

### Account administration and appearance

A signed-in administrator can open **Account → Manage accounts** to view paginated accounts and edit a student's name and email. Deleting a student account requires confirmation and permanently removes its associated enrollments, lesson progress and favorites. Administrator accounts cannot be changed or deleted through this page. The API independently enforces administrator authorization; passwords are never displayed. The local development administrator is the existing `admin@example.test` account and its generated password is stored in the Docker secrets volume as described above. Do not use demo credentials in production.

The moon/sun button in the header switches between light and dark appearance; the choice is saved in a first-party cookie for one year.

Administrators can search accounts by name or email; the count and pagination reflect the search results. Successful runs of `check_all.py` remove their temporary users.

For hosting prerequisites and unresolved video persistence, see [deployment preparation](docs/DEPLOYMENT.md).
