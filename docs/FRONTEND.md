# Frontend study guide

The frontend is in `web/`. It uses Next.js App Router, React, TypeScript and Tailwind CSS. Server Components are the default; interactive forms, video playback and live updates use client components. Read this guide alongside [ARCHITECTURE.md](ARCHITECTURE.md) and the [current requirement table](CURRENT_REQUIREMENTS.md).

## Main routes and components

- `app/page.tsx`, `app/courses/page.tsx` and `app/courses/[id]/page.tsx` render the home page, catalog and course details. `components/CatalogControls.tsx` provides filters, sorting and pagination. A course detail includes information, lesson availability, authenticated actions and progress.
- `app/register/`, `app/login/`, `app/account/` implement account flows. Server actions call the API; `lib/session.ts` manages the HttpOnly session cookie and `lib/dal.ts` checks the current session. `lib/safe-next.ts` constrains return paths after login. The API independently verifies permissions.
- `app/my-courses/` uses GraphQL for the signed-in student's courses and progress. `components/CancelEnrollment.tsx` handles cancellation. `app/favorites/` and `components/FavoriteButton.tsx` expose the favorites candidate feature.
- `app/admin/courses/` supplies course and lesson management. `components/UploadLesson.tsx` handles the upload interaction; the API validates authorization and content. `app/courses/[id]/lessons/` and `components/LessonPlayer.tsx` provide playback and progress. `app/api/lessons/[id]/video/route.ts` forwards a protected stream and Range headers without exposing the bearer token to browser JavaScript.
- `components/LiveCounters.tsx` obtains a short-lived connection ticket and connects to the WebSocket, updates public counters and reconnects. `app/assistant/` and `components/AssistantForm.tsx` access recommendation, search and question endpoints. Links and feedback depend on API results.
- `app/loading.tsx`, `app/error.tsx`, `app/not-found.tsx` and route-specific boundaries provide common states. `app/layout.tsx` and `app/globals.css` define shared layout and styles; `components/ui/` contains reusable controls. Legacy language and filter pages remain from semester work.

## Request and security flow

On a server-rendered page, Next.js calls FastAPI and renders returned data. For a mutation, a Server Action validates input and forwards the user's session token; FastAPI authorizes the operation. The cookie is HttpOnly and SameSite, and production uses Secure. The frontend applies Origin checks and a nonce-based Content Security Policy through `proxy.ts`. These frontend measures complement backend authorization; hiding a button is not a permission check.

`npm run lint` and the Docker production build passed locally. Headless Chrome verified the main student flow and admin upload. Lighthouse Accessibility scored 100 on the catalog, course detail and login on the tested snapshot; five public pages had no document overflow at 360 or 1280 px in automated checks. Manual keyboard navigation and remaining form/error states still need verification. See [IMPLEMENTATION_PROGRESS.md](IMPLEMENTATION_PROGRESS.md).
