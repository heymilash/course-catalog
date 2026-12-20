# Seven-minute defense demonstration — draft

This script describes the target; rehearse and replace expected results with verified evidence after implementation. Prepare screenshots or a short recording for network/provider failure.

| Time | Action | Expected result |
|---|---|---|
| 0:00–0:45 | Guest opens catalog, filters and opens course/lesson list | Public information is visible; a protected action redirects to sign-in with safe return. |
| 0:45–1:30 | Register a new student | Signed in automatically, account and empty courses visible. |
| 1:30–2:15 | Enroll and open lesson | Enrollment succeeds and course appears under My courses. |
| 2:15–3:00 | Play, seek and mark completed | Protected video seeks; progress and next lesson update. |
| 3:00–3:40 | Two signed-in windows: like/enroll | Other window updates counters without reload; connection status is visible. |
| 3:40–4:40 | Admin creates/edits lesson and uploads video | Upload status is shown; resulting published lesson is visible. |
| 4:40–5:40 | Assistant recommendation, semantic search and grounded answer | Linked courses/sources appear; unmatched question returns fixed fallback. |
| 5:40–6:35 | Demonstrate selected extra features | Every selected feature meets its criteria. |
| 6:35–7:00 | Show check runner and CI, hand off to architecture | Latest evidence is green and corresponds to demonstrated revision. |

Before defense choose and record **three actually tested semantic queries** whose relevant results contain no matching words, plus one verified out-of-catalog question. Mock hashed bag-of-words does not establish synonym understanding; test semantic examples in live mode and record observed results and fallback. No such queries have been verified yet.
