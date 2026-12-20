# Final project proposal — draft

This is a planning draft, not evidence that features have been approved. The user identified four members; the proposed allocations in `TEAM.md` and the feature selection must be agreed before stage 2 submission. The finished proposal must be kept within two pages.

## Goal and selection

Extend the existing lab-9 Course Catalog into an accessible video-learning application. Candidates: **Favorites** (1 point: unique student/course pair, personal add/remove/list and visible state) and **Tags and filter** (1 point: tags/course_tags, admin editing, `?tag=`, popular tags and no N+1). For four members add **Similar courses** (1 point: public results from stored embeddings, excludes the current course and makes no provider call). Initial code exists for these three candidates, but their complete criteria and team selection still require verification. Three members need two points; four need three. Every feature requires UI, API, database, authorization, migrations where appropriate, error handling, states and at least one negative check (FX-02).

## Proposed data and architecture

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

Browser → Next.js 16 → authenticated FastAPI calls → PostgreSQL 18 and private video volume. Public catalog reads may go browser → API; authenticated WebSocket uses a one-use ticket. See `ARCHITECTURE.md` for the proposed boundaries. Exact extra routes and permission rows remain to be designed and added to that document: favorites are owner-only; tag modification is admin-only and tag reading public; playback positions are owner-only.

## Risks and schedule

Main risks: open legacy access paths, authenticated video streaming and cleanup, shared repository migration, team coordination, deployment persistence, AI cost and provider availability. Proposed sequence: week 10 security and registration; 11 containers, admin and upload; 12 playback, progress and WebSocket plus feature skeletons; 13 mock/live recommendations; 14 search/RAG, features, documentation and freeze; 15 deployment and defense. Each stage needs assigned issues, a reviewed PR from every member and acceptance checks. Proposed owners: Milana (frontend), Nikolay (backend), Daulet (data/security), Maksim (DevOps/AI); these are unconfirmed allocations, not completed contributions. Record actual merged work only in `TEAM.md`.
