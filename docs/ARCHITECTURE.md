# Architecture and decisions

The implementation is under review. This document describes the local branch and explicitly identifies decisions or checks that still need confirmation; it is not a production readiness statement.

```mermaid
flowchart LR
  B[Browser] -->|public catalog reads| A[FastAPI]
  B -->|pages and authenticated actions| N[Next.js]
  N -->|server-side Bearer token| A
  B -->|single-use ticket| W[FastAPI WebSocket]
  W --> A
  A --> P[(PostgreSQL 18)]
  A --> V[(Private video volume)]
  A --> O[Mock or OpenAI API]
```

The browser accesses FastAPI directly for public reads and a ticket-authenticated WebSocket; authenticated writes, AI, upload and playback go through Next.js. `web/lib/session.ts` keeps the JWT in an HttpOnly cookie. `web/lib/dal.ts` verifies it with `/me`; `web/proxy.ts` is only an early redirect and adds security headers. `web/app/api/lessons/[id]/video/route.ts` streams video in both directions; it checks the upload Origin and forwards Range. API permissions remain authoritative. `api/services.py` contains some shared business rules; lesson and feature routes still need review for further service-layer consolidation (API-04).

```mermaid
erDiagram
  USERS o|--o| STUDENTS : links
  STUDENTS ||--o{ ENROLLMENTS : owns
  COURSES ||--o{ ENROLLMENTS : has
  COURSES ||--o{ LESSONS : contains
  STUDENTS ||--o{ LESSON_PROGRESS : records
  LESSONS ||--o{ LESSON_PROGRESS : has
  STUDENTS ||--o{ FAVORITES : owns
  COURSES ||--o{ FAVORITES : saved
  COURSES ||--o{ COURSE_TAGS : has
  TAGS ||--o{ COURSE_TAGS : categorizes
  COURSES ||--o| COURSE_EMBEDDINGS : indexed
```

## Permission contract

Specification section 5.1 remains authoritative. The following is the intended contract and must be verified for every REST route, GraphQL field and WebSocket operation; implementation status is tracked separately.

| Operation | Access |
|---|---|
| `GET /health`, `POST /auth/register`, `POST /auth/login` | Public |
| `GET /courses`, `GET /courses/{id}`, `GET /stats/courses`, `GET /courses/{id}/lessons` | Public; non-admin lesson lists show only published public fields |
| `POST /courses/{id}/like` | Signed-in |
| `POST /courses`, `PUT/DELETE /courses/{id}` | Admin |
| `POST /courses/{id}/lessons`, `PUT/DELETE /lessons/{id}`, `PUT /lessons/{id}/video` | Admin |
| `GET /lessons/{id}`, `GET /lessons/{id}/video` | Admin, enrolled student, or any signed-in user for a preview. Unpublished drafts are 404 to non-admins. |
| `PUT /lessons/{id}/progress` | Enrolled student only |
| `GET /courses/{id}/progress` | Signed-in; zero progress if not enrolled |
| `POST /enrollments`, `DELETE /enrollments/{id}` | Owner or admin |
| `GET /enrollments`, `POST /students` | Admin |
| `GET /students/{id}`, `GET /students/{id}/enrollments` | Owner or admin |
| `GET /me`, `GET /search`, `POST /ai/recommend`, `POST /ai/ask`, `POST /ws/ticket`, `/ws` | Signed-in; WebSocket also requires an unused ticket and matching Origin |
| `GET /favorites`, `PUT/DELETE /favorites/{course_id}` | Student's own favorites, inferred from the token |
| `GET /tags`, `GET /courses/{id}/similar` | Public |
| `POST /tags`, `DELETE /tags/{name}`, `PUT /courses/{id}/tags` | Admin |

GraphQL: `courses`, `course`, public lesson metadata, lesson counts, duration and enrolled count are public. `me` requires sign-in; `students`, global `enrollments` and `Course.enrollments` require admin. `student`, `Student.enrollments`, `Student.email` and `Enrollment.progress` require owner/admin. `enroll` requires owner/admin and `likeCourse` requires sign-in. Business errors belong in `userErrors`; permission refusals are GraphQL errors. New routes or permission changes must be added here and to `check_all.py`.

## Decisions and alternatives

1. **Other users' objects:** the API uses 403 for a signed-in non-owner. Alternative 404 conceals the object's existence; a consistent 403 makes permission failures clear. Confirm uniformity across all new routes.
2. **Login attempt counter:** an in-process per-email counter supports the required single worker. Redis or a shared database would support multiple instances. Counters reset on restart and are not shared; email-only limits permit an attacker to lock someone else's address.
3. **WebSocket authorization:** 30-second one-use random tickets are obtained through a server action. A JWT in a URL could be recorded by intermediaries. Origin and connection/message limits are also checked.
4. **Broadcasting:** a process-local registry is sufficient for the specified one API worker. Multiple instances would miss one another's clients and tickets; PostgreSQL LISTEN/NOTIFY or Redis and shared ticket state would be needed.
5. **Embeddings:** PostgreSQL `real[]` plus Python cosine similarity is simple for the small catalog; pgvector would scale better. `SEARCH_MIN_SCORE` defaults to 0.2. On the local mock dataset, four trial queries placed the expected topic in the first two results: `React interfaces` (Modern Frontend 0.500), `Python APIs` (Backend with FastAPI 0.500), `PostgreSQL relational` (PostgreSQL Databases 0.535), and `Docker containers` (Docker Foundations 0.577). The first query also ranked TypeScript Basics above Modern Frontend, and several low-scoring unrelated matches appeared; the 0.2 threshold favors recall and requires review for a real provider. The mock hashes words and does not establish semantic or synonym understanding; repeat the selection with live embeddings before defense.
6. **Video:** private named volume, randomly named files and authenticated raw streaming; Next.js Route Handlers avoid Server Action and proxy body limits. HTTP Range allows seeking. Storage is local to one instance; multiple API hosts require a shared storage design. Cleanup after a database/file-system failure and concurrent replacement still need fault-injection tests.
7. **Local secrets:** a one-shot Compose service generates development secrets into a named volume; the application images and `.env.example` do not contain real credentials. In production explicit environment secrets are mandatory. A secrets manager would be preferable for a larger deployment.

## Known limits and outstanding validation

The specification excludes email verification, password recovery, 2FA, refresh/revocation, one-like-per-user, multi-instance deployment, transcoding/HLS/CDN/cloud storage, payment, email, required translations and a mobile app. JWT expiry defaults to 15 minutes; logout deletes the cookie but does not revoke a copied token. Uploaded files are limited to video and explicitly selected features. Public HTTPS deployment, live AI with a user-provided key, full dependency and fault testing, accessibility and final review are not yet established. The original API history is in a separate repository; copying files into `api/` did not merge that history.
