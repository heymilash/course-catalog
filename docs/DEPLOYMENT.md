# Deployment preparation

The application requires a Next.js web service, a FastAPI service, and PostgreSQL. These instructions do not claim that a public deployment has been created or verified.

## API

Provide `DATABASE_URL`, `SECRET_KEY`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` as private runtime environment variables. Never reuse development secrets or put values in Git. URLs beginning with `postgres://` or `postgresql://` are normalized for the installed psycopg driver. The API respects `PORT`. Set `ENV=production`, `GRAPHQL_INTROSPECTION=false`, and set `FRONTEND_ORIGIN` to the exact HTTPS web origin. The administrator password must be at least 15 characters in production.

For ephemeral hosting, `VIDEO_PERSIST_POSTGRES=true` backs up each authenticated video upload to PostgreSQL in chunks of at most 1 MiB, in the same database transaction as video metadata. On API startup, missing or truncated video files are restored atomically from complete backups before serving requests. Videos remain files under `VIDEO_DIR` and are served only through the authenticated range route. This is suitable only for a small demo: the free database has limited space and does not provide managed backups. Monitor capacity and retain independent backups. Existing uploads made before enabling the setting are not automatically copied to the database and must be migrated and verified separately.

`SEED_SAMPLE_CONTENT=true` explicitly adds the development sample catalog and five-second sample videos to a new deployment, but creates no demo student accounts in production. They are placeholders, not real lesson recordings. Production does not seed content by default. Use actual authorized course material if available.

## Web and verification

Set the web service `API_URL`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_WS_URL`, and `FRONTEND_ORIGIN` to the correct public HTTPS/WSS endpoints. Public variables must not contain secrets. `NEXT_PUBLIC_*` values must be present when the frontend image is built. Use a separate cloud database; local data and accounts are not migrated automatically.

Before sharing a public URL, verify HTTPS, environment configuration, authentication, session cookies, registration, CORS, course pages, enrollments, video upload, access controls, playback and seeking, recovery after server replacement, WebSockets, and AI behavior. The assistant is currently in mock mode unless a supported live provider is configured and tested. Student registration still accepts eight characters at the project owner request, which conflicts with the 15-character SEC-02 requirement.

A local isolated production-mode Docker smoke test used environment-only secrets and an empty disposable PostgreSQL database, seeded sample lessons, uploaded a video, replaced the entire API container and verified protected HTTP range playback of both uploaded and sample videos. This does not verify any external host, public HTTPS endpoint or long-term availability.
