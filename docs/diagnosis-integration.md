# U1.5 diagnosis integration plan

Review baseline [d7469a3](https://github.com/YashKumar14/api-doctor/commit/d7469a35bf92081f9965c50dbcff84c07a877a60). This is a proposal for feature/b4-diagnosis. **Do not wire runtime components until B3c passes personal-laptop verification.** The current endpoint still returns only an analysis ID. No new package, service or paid provider is needed.

## Acceptance review

| [U1.5 requirement](requirements.md) | Verified in source and unit suite | Remaining proof |
|---|---|---|
| Show failed checks and a safe excerpt | Failed indices, kind, pointer, typed differences, actual status, documented flag, response type and required names | Render in the authenticated project and check disclosure after access changes |
| Distinguish observations from hypotheses | Server constructs facts. A mock ranks references to those facts. Fixed text supplies tentative causes and concrete checks | Separate UI sections and a visible mock or fallback label |
| Preserve evidence and editing on provider failure | Invalid selections, timeouts and declared outages keep all failed observations and one action | Preserve an unsaved draft during errors and allow authorized manual editing independently |
| Never decide verdicts or dispatch | The module consumes an existing failed run. No executor or mutation interface reaches the provider | Assert unchanged history and zero worker calls across the whole HTTP and browser path |

A project needs a real failed checked run. The current seeded Send path produces unchecked runs. Use synthetic persisted failures in integration fixtures first. For full product acceptance, produce a failure via reviewed deterministic execution. Never change a historical verdict or bypass a worker check to create a demo.

## 1. Extend the existing HTTP contract

Keep POST `/api/v1/projects/{project_id}/runs/{key}/diagnosis` in [domain.py](../backend/auth/domain.py). Explicitly validate an empty JSON object. Reject client-supplied evidence, identity, provider choice or instruction text. Preserve Host, Origin, request size, Bearer and no-store controls. Accept only an explicit user action.

Propose HTTP 200 with the existing `analysisId` and an additive `diagnosis` field containing the [typed Diagnosis](../backend/analysis/models.py). Test the existing ID reader before rollout. If a consumer rejects extra keys, retain its shape and negotiate the expanded representation explicitly. Use the same result on creation and reuse. Avoid a second endpoint or duplicate fallback writer.

| Outcome | Handling |
|---|---|
| Invalid credentials or expired, disabled or revoked session | 401, clear protected browser state |
| Unknown or inaccessible project, foreign or missing run or revision | 404 without indicating which object exists |
| Visible project lacks required grant, or project archived | 403 even on reuse. Archive restrictions apply to Admin too |
| Pass, error or unchecked verdict | 409, no provider or write |
| Invalid body | 422, sanitized Problem |
| Expected provider outage or invalid ranking | 200 with deterministic fallback if authorization and storage succeed |
| Inconsistent persisted evidence or unavailable store | Fail closed with a generic Problem. Log a correlation ID without record contents. Never invent or partially return an analysis |

## 2. Keep scope valid across provider work

Current `permit` uses the transaction-yielding `Current` dependency. Calling the provider inside that handler would hold a database session across the await. Follow the short transactions in the execution controller. Move orchestration into a diagnosis service, use the existing identity and service dependencies and share one authorization helper for both phases.

1. **Read.** Validate the access token, call `live`, then use `authorize` for project visibility and diagnosis.create and `require` for results.read. The effective grants are project.read, results.read and diagnosis.create. Use current database permissions, including custom roles. Admin still selects a project. Load via `Runs.load` and `Cases.load(run.revision_id)` using the same Scope. Verify verdict, pinned revision and ordered result coverage. A UUID match alone is insufficient.
2. **Reuse or detach.** Look up an existing analysis through the run → revision → case → operation → specification project join. Validate and return a safe existing row with audit in this transaction. For a miss, detach only the data needed for projection, end the transaction and release all locks. Never pass ORM objects, credentials or a database handle to a provider.
3. **Rank.** Call the existing [diagnosis service](../backend/analysis/__init__.py) once outside the transaction. Keep the injected adapter application-controlled. Pass only immutable issue codes and failed indices to ranking. No background retries or fixture execution.
4. **Reauthorize and store.** Check token expiry again and repeat live identity, visibility, grants, archive state and scoped parent resolution in a fresh transaction. If the caller lost access during ranking, discard the result. Retain existing database locking for archive versus writes. Recheck disclosure permissions before returning the winner. Keep the identity and session bound to the original caller.
5. **Respond after commit.** Map typed failures through the current Problem handler. On ambiguous commit, permit a later explicit lookup through the same POST. Never retry an execution.

## 3. Preserve immutable analysis history

Refactor [Analyses.diagnose](../backend/storage/history.py) into scoped lookup and insert-or-load operations. Keep the existing analyses schema and unique run_id constraint. Persist only server-generated ID, run, actor, source, contract_excerpt, hypotheses and next_steps. Rebuild observations from immutable assertion results and the pinned contract using the shared projection. Never persist provider bytes, prompt text, input headers or raw bodies.

- Use INSERT ON CONFLICT DO NOTHING followed by a separate project-scoped SELECT under READ COMMITTED. Concurrent calls may rank twice. Always return the stored winner, including its ID and source. Audit the authenticated call in the same transaction. Roll back both on write failure.
- Validate JSONB on read. Convert JSON arrays to the strict tuple representation using JSON validation. Compare stored excerpt to the recomputed excerpt. Validate suggestion pairs against approved catalogue text and failed indices. Diagnosis accepts arbitrary strings in its text fields, so schema validation alone cannot establish safe origin. Treat unexpected or contradictory records as unavailable.
- Recognize only the exact legacy fallback shape written by B3c (status-only excerpt matching the run, empty hypotheses and the single existing inspection step). Preserve its ID and source. Reconstruct a display-only fallback from the first failed signal and the current safe excerpt using the shared formatter. Never overwrite the original row or present regenerated text as saved model output. Include a legacyProjection boolean alongside analysisId and diagnosis, true only for this case. Agree on a versioned representation before changing the catalogue or adding any other provider.
- Existing schema supports these fields. Verify Alembic drift and rollback on disposable data. Do not introduce a migration unless the reviewed representation needs one.

## 4. TanStack Query and reusable UI

Extend the shared [frontend client](../frontend/api.ts) with strict Zod schemas for the response, issue codes, source, typed differences and reason. Require the requested run ID, unique failed indices, bounded paired guidance lists and valid pointers. Do not accept additional sensitive fields. Use existing request, Failure and session generation handling.

- Add a feature hook using useMutation for the user-initiated POST. Use the existing resource key factory with actor and the full project/run diagnosis path. Do not run this POST on mount, focus, reconnect or cache invalidation. Disable retries and block double submission with a synchronous lock plus pending state.
- Use a single source for displayed data. Store a validated success under its scoped query key only while the same session, project, run and permissions are current. Discard late responses after a switch, logout or permission loss. Reset mutation state and remove scoped cached diagnoses on those changes. Clear denied or stale data before rendering an error. Do not persist results in browser storage.
- History and verdicts do not change. Avoid broad invalidation. Refresh only an affected audit list or a future analysis indicator. Do not refresh the worker gate or submit another run.
- Compose DiagnosisPanel with the existing Button, Alert and Load primitives. Show the action only on eligible failed runs. Use EvidenceList for ordered differences and ContractExcerpt for actual-status facts. Use GuidanceList for separately labelled hypotheses and next steps, with a mock or fallback badge. Map zero-based indices to a consistent visible check number without reordering facts. Avoid parsing display prose as an authority for check identity.
- Render strings as escaped text. Preserve JSON types, including false and zero. Distinguish missing, null and withheld with reason-aware labels. Use semantic headings, labelled controls, live progress, keyboard focus and wrapping values at narrow widths.
- Keep the editor outside panel loading and error boundaries. Edit opens a local draft only with case.write and an active project. Retain an existing unsaved draft. No automatic corrections, saves or reruns. Provider failure must never block editing. On access loss, discard protected state even if an edit was pending.

## 5. Verification sequence after the gate

| Layer | Required checks and expected evidence |
|---|---|
| Provider and projection | Exercise a late coroutine, cancellation, non-byte output, 512 versus 513 bytes, duplicate JSON members, unknown or repeated indices, 128 failures, and mixed failures. Confirm exactly one request, safe fallback, no leaked markers and no verdict changes |
| HTTP and policy | Test anonymous, disabled, revoked, Admin, Developer, Tester, Viewer and custom grants missing each permission. Check inaccessible IDs, foreign parents, archived projects, unexpected body keys and all ineligible verdicts. Denials must not invoke ranking or write records |
| PostgreSQL | Use two connections and a barrier around ranking. Revoke membership, disable the user or archive during the pause. Assert no leaked response. Race two permitted requests and assert one row, one ID, scoped audit and identical responses. Cover legacy rows, corrupt JSON, rollback, restart and no connection held during ranking |
| React and Query | Use isolated clients, pending and denied requests, wrong run ID, duplicated click, account/project switch in flight, expired session, fallback, empty state, keyboard navigation and typed nulls. Check mutation counts, cache removal and unchanged editor state |
| Playwright | Sign in, select the authorized project and open a checked failure. Compare observed check and contract, request diagnosis, verify source and action, reopen after reload and confirm reuse. Exercise fallback and manual editing. Check Viewer denial and a project switch. Capture request counts proving diagnosis never called Send |
| Release | Run [existing checks](../evidence/04-test.md) on the reviewed integration head. Record combined coverage, permission-race outcomes, redaction inspection, SonarQube findings and remaining risks. Keep B3c and diagnosis results separate |

The module handles declared provider outages and timeout exceptions. Its cooperative timeout cannot stop a blocking adapter. An adapter must cap reads before buffering, translate expected transport errors to ProviderUnavailable and propagate cancellation. Keep programming errors visible to maintainers through sanitized reporting. No live adapter is proposed.
