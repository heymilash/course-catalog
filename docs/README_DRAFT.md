# Course Catalog — proposed team README

**Draft for the future shared repository.** The Compose commands, public URL, accounts and CI badge below are placeholders until they have been implemented and verified. The current project still consists of the frontend repository and the separate `course-catalog-api` repository; for current lab setup use the existing root README and the API README.

Course Catalog is a web application for discovering courses and learning from video lessons. Students will be able to enroll, track progress and receive catalog recommendations; administrators will manage courses and lessons.

## Intended clean startup

After the repositories have been integrated and Compose has been implemented, replace `<team-repository-url>` and verify these exact commands from a clean clone:

```sh
git clone <team-repository-url>
cp .env.example .env
docker compose up --build
```

The first command assumes the cloned directory is the working directory for the other commands; document how to enter it in the final README without presenting a failed three-command sequence as verified. The specification itself lists three commands but does not include `cd`; clarify this practical ambiguity with the instructor if exact command count is assessed. Do not claim a working clean startup until tested.

Intended local addresses: frontend `http://localhost:3000`, API documentation `http://localhost:8000/docs` in development. Demo accounts: **to be documented after idempotent development seed is implemented**; never publish real secrets. Final check: `python check_all.py` once implemented. Public HTTPS deployment: **not verified**. CI badge: **add after the workflow exists and is green**.

See `docs/ARCHITECTURE.md`, `docs/REQUIREMENTS.md`, `docs/DEMO.md`, `docs/AI_USE.md` and `docs/TEAM.md`. Replace this draft and the laboratory README only after the team repository and instructions are actually ready.
