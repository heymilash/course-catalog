# DevOps and AI study guide

## Local operation and delivery

Root `docker-compose.yml` starts PostgreSQL, FastAPI and Next.js with health checks and named volumes for database, videos and local development secrets. `scripts/bootstrap_secrets.py` creates local secrets without committing them; `api/start.sh` applies migrations and initializes the development dataset. `api/Dockerfile` and `web/Dockerfile` build application images; `.env.example` documents configuration. The README has startup and verification instructions. Keep real credentials out of Git and chat.

`.github/workflows/ci.yml` defines lint, build, Compose startup, migration check and the integration runner for PRs and pushes to `main` or `master`. It exists locally and has not yet produced a verified GitHub run. `check_all.py` creates its own test fixtures and checks REST, GraphQL, videos, WebSocket, mock AI and extra features; it must not run against production. The latest local snapshot passed 160/160 twice. 11 API tests and local lint/build also passed. The `IMPLEMENTATION_PROGRESS.md` log distinguishes tested facts from remaining work.

A real public HTTPS deployment with persistent database/video, production environment and protected database networking has not been configured or verified. Its host, credentials, costs and recovery approach require team decisions. Review migrations, backups, rate-limit storage, HSTS, CORS and secret management before production.

## AI data flow

`api/ai_routes.py` receives authorized requests and applies a shared per-user limit. `api/ai_service.py` constructs recommendations, embedding search and retrieval-based answers; `api/reindex.py` rebuilds embeddings when needed. The assistant UI is under `web/app/assistant/`. The local default is a deterministic mock; it needs no API key or network, but hashed word overlap does not prove semantic understanding.

Live mode uses the OpenAI SDK on the server with environment-supplied model names and API key. The [official quickstart](https://developers.openai.com/api/docs/quickstart) and [embeddings documentation](https://developers.openai.com/api/docs/guides/embeddings) describe the provider APIs. No live paid request was made or verified. Before defense, authorize any cost, set the key privately in the selected environment, test provider failures and verify the required semantic examples and grounded answers. Do not log prompts, personal data or secrets.

Recommendation candidates and source material come from catalog data; search compares vectors and uses a configured threshold. The local mock and safeguards have automated coverage for selected cases. Provider reliability, semantic quality, all prompt-injection cases and production costs remain to be tested. [AI_USE.md](AI_USE.md) records actual AI assistance honestly.
