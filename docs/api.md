# B3c local HTTP API

Use the same loopback origin as the UI and prefix all paths with /api/v1. Send the matching Origin on writes, application/json for forms and {} for bodyless POST actions. Use UUIDs for resource IDs. Supply Authorization with scheme Bearer and the in-memory accessToken for protected calls. Never include secrets in URLs. GET /health is public.

## Sessions

- POST /auth/login accepts username and password. POST /auth/refresh rotates the opaque doctor_refresh cookie. Both return accessToken and expiresIn, a positive integer in seconds capped by the remaining session lifetime. The browser schedules rotation at 80% of this interval and lets the last partial minute expire without another rotation. JWT lifetime is at most 15 minutes and a new session lasts at most seven days. Both can be shortened through the [runtime settings](../README.md#runtime-configuration). The HttpOnly SameSite Strict cookie is limited to /api/v1/auth. Local HTTP requires a trusted machine and other local services. Never publish this configuration.
- POST /auth/logout revokes the session. POST /auth/password takes current and password and revokes all sessions for that account. New passwords require 15–128 characters.
- GET /auth/me returns identity and system permissions. GET /projects returns visible projects with current rights. Lists here and in management use offset in pages of 50.

## Administration

Prefix these routes with /admin. Every read and mutation requires the active global Admin assignment and its corresponding reserved permission. New records return an id. Other successful mutations return 204.

| Path | Methods and fields |
| --- | --- |
| /users | GET or POST username, password |
| /users/{id} | PATCH displayName or active |
| /users/{id}/password | POST password |
| /users/{id}/roles | PUT admin boolean |
| /roles | GET includes builtIn, POST takes code, label and project permissions |
| /roles/{id} | PATCH label or DELETE unused custom role (409 for default project roles or roles in use) |
| /roles/{id}/permissions | PUT permissions to replace grants |
| /permissions | GET supported policy codes |
| /permissions/{id} | PATCH description for a project permission |
| /projects | GET or POST name, slug |
| /projects/{id} | GET or PATCH name or archived |
| /projects/{id}/members | GET |
| /projects/{id}/members/{userId} | PUT roleId or DELETE assignment |
| /audit | GET events |

## Project data

Prefix with /projects/{projectId}. Each request checks the live account, session and current project rights. Archived projects retain history.

- POST /specs takes a raw B2 JSON or YAML contract up to 1 MiB and returns specId. GET /specs/{id} returns normalized operations.
- GET /cases accepts after. POST /cases accepts operationId, draft and optional baseRevisionId. GET /revisions/{id} returns an immutable revision.
- GET /seed returns the sample identifiers. GET /ready checks worker availability. POST /runs accepts revisionId and variant "normal" for the fixed local sample only. Never automatically retry a submission.
- GET /runs takes caseId and optional cursor. Use next for the next page. GET /runs/{id} reads a result. POST /runs/{id}/diagnosis returns analysisId for the local fallback. GET /comparison accepts baselineId, currentId and optional download=true.

Expect 401 for invalid or revoked credentials, 403 for denied actions, 404 for invisible projects or missing scoped resources, 409 for conflicts, 422 for invalid fields, 429 for throttling and 503 for unavailable dependencies. A failure after worker admission can leave the outcome uncertain. Check history before any manual resubmission.

## Authentication failures and cache lifetime

Duplicate Host or Authorization headers are rejected. A wrong current password on an otherwise authenticated password change returns 403. A 401 on a protected call ends the browser session locally and clears protected queries. A successful password change revokes every session for that account. Never retry a refresh or mutation after an ambiguous response. A concurrent refresh replay invalidates even the winning token family. Sign in again.

Project selection and administrative lists use offset 0–100000, up to 50 rows per response. A list can change between pages. Run history uses a project-scoped case and cursor. A selected project needs both run.execute and results.read at admission. Archive blocks execution even for Admin. See [role defaults](auth-design.md#roles-and-permission-model--revised-with-participant-approval).

## Response correlation

The HTTP boundary assigns a fresh X-Request-ID and ignores client-supplied IDs. Handled failures return code, message and matching requestId. Early denials receive the same no-store and browser protection headers. The server records a JSON event with ID, status and milliseconds to response headers. In-request audit inserts share the ID. This does not guarantee an audit row for a denied or rolled-back action. Never log raw URLs, credentials, SQL values or error text.

The audit UI requests one 50-event page at a time. Offset pagination can shift during concurrent inserts. GET /health reports process liveness only. Worker verification and project authorization remain mandatory for Send.
