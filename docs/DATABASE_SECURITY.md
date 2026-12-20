# Database and security study guide

## Database

PostgreSQL is the application database. `api/db.py` creates SQLAlchemy sessions; `api/models.py` defines courses, students, users and enrollments plus lesson, completion, embedding, favorite and tag entities. Relations and uniqueness constraints prevent duplicate associations and support ownership checks. Enrollment associates a student and a course; a user account is associated with a student or carries an administrative role.

Alembic is the schema source of truth. Migrations `0001`–`0003` originated in the existing API; `0004` adds lessons/progress, `0005` embeddings, `0006` favorites and `0007` tags. Apply migrations instead of manually changing production tables. A fresh PostgreSQL 18 migration and `alembic check` passed locally. `api/seed_demo.py` adds development demo data idempotently; database and video files are separate Docker volumes. Local restart retained 12 courses and nine video files. The separate laboratory database repository is historical and was not modified.

## Authentication and authorization

Passwords use Argon2 through `pwdlib`; tokens are checked server-side. Registration validates the password policy and creates related records atomically. Login returns generic failures, uses a dummy hash for unknown accounts and limits repeated attempts. The frontend stores its token in an HttpOnly cookie, uses safe return paths and forwards authenticated actions. Role and ownership checks protect REST, GraphQL, uploads, progress and WebSocket access. Each endpoint and negative case still needs review against the official access matrix.

SQLAlchemy binds values rather than interpolating them into SQL; sorting/filtering choices require validation. React normally escapes text. The frontend adds a nonce CSP and security headers; exact CORS origins and Origin checks limit browser cross-origin actions. Video is stored with generated filenames, checked signatures and size limits, streamed through authorized paths, and delivered with range support. WebSocket uses short-lived one-use tickets, origin checks and connection/message limits.

Rate limits and live connection state are in process memory; assess multi-worker/distributed deployment before relying on them. Production must use HTTPS, strong independent secrets, restricted network exposure and persistent storage. Never commit environment secrets. Historical documentation contained old public demo credentials; they are removed from the current file but remain in Git history. Determine whether any were reused, rotate reused secrets and agree the history issue with the instructor. No history was rewritten.

Security tests and dependency scans passed for specific local snapshots, but a complete threat review, full permission matrix and public deployment configuration remain outstanding. See [CURRENT_REQUIREMENTS.md](CURRENT_REQUIREMENTS.md).
