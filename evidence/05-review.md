# Review — B3c, 2026-12-31 IST

Codex in the IDE conversation, exact displayed model unknown. Participant authorized feature commits and a PR subject to office-device restrictions and conditional merge gates. The configured checkout path was absent. Git status failed and shell git ls-remote could not resolve github.com. Used the authorized GitHub connector to read main 42b8d9b and feature 7be08fa (4 ahead, 0 behind, 49 changed paths), retrieve project source in a temporary review directory and publish fast-forward commits. Unpublished local work was unavailable and untouched. No elevated access, system changes or services.

## Findings and changes

- Rechecked results.read alongside run.execute after the worker probe. The backend uses fixed fixture and revision checks, scoped parent joins, current memberships, archived-write restrictions and post-dispatch checks. The worker transport changes in the original branch were type annotations. Socket ownership, verified boots, timeouts and global admission remain required.
- Checked the HS256 allowlist, issuer, audience, type, identity, lifetime and live database session. Tightened numeric dates and rejected duplicate Host and Authorization headers. Rotation locks a family and rereads token state. Use database wall time for expiry and consumption after waits. Replay commits revocation before 401. Argon2id verification uses a dummy hash and bounded off-thread work.
- Inspected the management dependencies and scope constraints, reserved codes, serialized last-admin changes and disable/reset revocation. Inspected bound SQL, pagination limits, audit ordering, generic errors, same-origin writes and absence of user-selected worker URLs. No new outbound route. No claim of penetration testing.
- The old password route excluded every 401 from expiry handling. Distinguish wrong current password (403) from invalid session (401). Drop inactive queries immediately, hide stale assignment choices on query errors and avoid false empty announcements. Existing results rendering already checked permissions. Refetch and server checks remain essential.
- New owner-only retention and migration need live PostgreSQL verification. No default audit deletion. Added tests for expiry policy, replay lineage, cross-project reads, permission checks, archived execution, duplicate headers and browser expiry.
- Normalized mixed encoding in PROGRESS.md. Checked original bytes by reversing the connector decoding with iconv and comparing git hash-object to the remote blob.

## Static evidence and limits

Used GitHub compare and source reads, git diff --no-index and targeted review of changed code, configuration, tests and evidence. Checked added lockfile registry URLs. Python ast.parse accepted 43 Python files. node --check frontend/api.ts and node --check quality/eslint.config.mjs emitted no errors. git diff --no-index --check against the downloaded originals emitted no whitespace diagnostics for changed files. Reviewed signing-key and credential handling and scanned source for common private key, GitHub token, AWS access key and JWT patterns. No matching credentials identified. This limited check does not certify history, dependencies or arbitrary secrets.

Risks still requiring verification include concurrent revocation and cleanup, database trigger behavior, permission changes between admission and recording, multi-tab refresh, accessibility, per-process limits and the HTTP-only cookie exception. Account creation and reset hash while the serialized admin transaction is open. Measure contention before scaling. Offset-based lists can shift during edits. No unrestricted deployment approval. See [pending verification](04-test.md).

Follow-up after hosted CI: added mocked transaction tests for committed replay denial, absolute expiry, digest-only replacement, inactive sessions and owner-only maintenance. These tests exercise service control flow. PostgreSQL locking and trigger behavior require the disposable suite.

## Continued B3c review, 2026-12-31 IST

Codex read draft PR 1 and compared the available temporary source snapshot with the GitHub tree at fa6e334 using git hash-object. The configured IDE checkout remained absent. Reviewed auth coverage in hosted run 52907852770. Management measured 44% and sessions 56% statement coverage before this follow-up.

The existing HTTP guards protected management calls. Added explicit reserved permission checks before service-level operations and target lookups as defense in depth. The database already prohibited deleting default roles, but the UI offered deletion and unused default roles could surface a generic storage failure. Expose builtIn from the backend, hide the action and return 409 for protected project roles. Preserve project permission editing. Added tests for denied service entry, reserved grants, last-Admin protection, account revocation, concurrent credential changes and the role UI. Database behavior still requires the disposable suite.

No office dependency installation, Docker, SonarQube, service startup or system changes. Local review used Python AST parsing, node --check and changed-file whitespace inspection. Hosted CI runs independently.

## Independent U1.5 diagnosis

Reviewed the existing scoped fallback and stored assertion types. Kept authorization, verdicts and raw fixture data outside the provider interface. The service allows only bounded references to failed checks, preserves typed differences and suppresses withheld evidence. Added a mixed-failure regression to check distinct guidance selection, the three-action cap, complete observations and unchanged run data. Static review and hosted unit coverage cannot verify future DB authorization, HTML rendering or behavior of a live provider. Those integrations are outside this independent branch.

### U1.5 acceptance review at d7469a3

Codex used the GitHub connector to verify the branch tip, draft PR 1 and hosted run 52943708361. Reviewed requirement U1.5, the four analysis files, tests, storage fallback, FastAPI authorization and browser query lifecycle against the source snapshot. Checked reviewed files against remote Git blob IDs with git hash-object. No local runtime tests or dependency installation.

The offline module preserves observations and separates suggestions. The existing endpoint still returns an ID only. U1.5 remains open until users can inspect evidence and retain authorized manual editing through provider failures. The [integration plan](../docs/diagnosis-integration.md) records these remaining boundaries.

- A matching revision UUID cannot establish project access. Require scoped parent resolution before projection and reauthorization after ranking.
- Existing timeout tests inject TimeoutError. Actual cancellation and blocked adapters are separate risks. Duplicate index values are rejected, but duplicate JSON object member names are not explicitly checked. Require unambiguous decoding before admitting an external adapter.
- A provider is trusted application code, not a sandbox. Source is currently mock for every successful selection. Keep live providers disabled. Verify provenance and enforce input and output limits before extending this interface.
- Frozen models can contain mutable lists or dictionaries. Never share mutable run snapshots across requests. Validate stored evidence before projection. Never derive missing fields from redaction or render unchecked persisted suggestions.
- Keep legacy fallback reads compatible and validate the concurrent insert winner. Verify cache isolation and the editor separately. No runtime behavior was changed during this review.
