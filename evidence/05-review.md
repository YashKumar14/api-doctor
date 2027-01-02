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

### B3c configuration review

Reviewed the backend, Compose, worker image inputs, frontend token schedule and existing checks. Fixed the dependency between the previous 12-minute timer and fixed 15-minute JWT lifetime. The server now sends a bounded expiresIn field. No browser environment variable or public settings endpoint. Known malformed runtime settings fail without echoing values. Unrecognized names are ignored and cannot override fixed security policies. The audit maintenance setting remains explicit and owner-only. See [configuration decisions](../docs/architecture.md#b3c-configuration-boundary).

Static checks used Python ast.parse, node --check frontend/api.ts and git diff --no-index --check against the prior source. No syntax or whitespace diagnostics. CI can check YAML mappings but cannot establish effective Docker mounts or isolation on the target laptop. Rate counters remain process-local. Changing session duration affects newly created families only.

## AD-B3C-AUD-001 · 2026-12-31 IST

Codex via IDE and GitHub connector, model GPT-6. [Assessment and follow-ups](../docs/production-readiness.md) cover the B3c tree, including worker, parser, SQL, UI, tooling and release controls. The IDE checkout was unavailable. Compared snapshot blob hashes against the GitHub tree at 3d12e07 with git hash-object. Worked in a separate temporary copy. No local application, database, service, dependency install or scanner run.

- Understand and Plan. Read repository instructions, goals, roadmap, tracker, design docs and evidence. Preserved validated settings, local trust boundaries and B4 separation.
- Build and Review. Reviewed diffs for guarded credential submission, paged audit reads, correlation and protected errors. Narrowed the exception handler after BLE001. Reused shared Python constraints and moved HTTP liveness into the storage overlay.
- Test. Python stdlib ast.parse on 49 Python files and json.loads on JSON files succeeded. bash -n db/start.sh and node --check on frontend/browser.mjs, frontend/playwright.config.mjs and quality/eslint.config.mjs succeeded. No tracked private-key headers, common GitHub/OpenAI token prefixes, credential-bearing PostgreSQL URLs or private environment paths matched the limited snapshot scan. This excludes Git history and runtime output. See [hosted results and pending commands](04-test.md).
- Document, Ship and Automate. Added the mandatory checklist, API behavior, assessment and manual checks. Hosted PR checks now include correlation in strict mypy. Draft PR 1 only. No release, merge or B4 changes.

## AD-B3C-VER-002

2027-01-02 IST · Codex IDE, model unknown. Base f3cf9b44b2ced77a967f318adf7d0c4de2d61acb. [Local and hosted evidence](04-test.md#ad-b3c-ver-002). No application changes. Revisited [AD-B3C-AUD-001](../docs/production-readiness.md) for local scope.

- Design reference. Renamed the untracked double-extension file with Rename-Item. Get-FileHash before/after and SHA-256 of git cat-file blob :docs/design/api-doctor-v10.html agree at 5CD87038DF84070CECB8E0AD45D7EF30CD8EF4D8CFD88656B17591AC93BF966A. Corrected plan and evidence links. Reviewed synthetic identities, example hosts, blank password forms, secret placeholders, masking and fetch sites before staging. No embedded credential identified. Keep external fetch controls unused. The Docker context excludes docs. A file-specific .gitattributes -text rule prevents automatic checkout conversion. Staged only that rule and HTML. Full git diff HEAD --check flags existing trailing whitespace at HTML line 64. Preserve bytes. Excluding that one file passes. git diff --check origin/main...HEAD passed.
- High, identity and isolation. Session and management tests, DB contention, protected HTTP, worker gates and key marker checks passed locally. Limited tracked-file scan found no common private key headers or GitHub, AWS access ID or OpenAI key patterns. History, all logs and dependencies were not exhaustively scanned. Keep loopback, current cookie/origin policy, two slots, fixture allowlist and bounded settings. Public deployment remains unsupported.
- Medium, maintainability and operation. backend/settings.py bounds all twelve tunables. Fixed Host, port and worker constraints are deliberate. backend/api.py maps safe errors and correlates logs. auth/domain.py still orchestrates requests directly. Preserve authorization during later service extraction. Storage integrity and recovery verified on disposable data. Backend owner still needs representative audit/history plans, pool and concurrent reset measurements, shutdown under load and broader strict typing. Initial stopped containers recovered, root cause unknown.
- Medium, delivery. Shared constraints, frontend lock and pinned workflow actions remain. Release owner to review floating Docker bases, apt and quality tooling transitive versions, dependency findings and clean-clone reproducibility. No unrelated upgrades. High, quality gate. Participant to supply approved free local Sonar setup and baseline, inspect report mapping, issues, hotspots and metrics before release.
- Low, UI. Added targeted denial/loading retry and browser regressions in frontend/App.test.tsx and frontend/browser.mjs. Participant accessibility and manual workflow review pending. No V10 implementation. Hold draft PR, release and shell branching until final evidence and participant approval.

## AD-B3C-SONAR-001

2027-01-02 IST · Codex IDE, model unknown. [Execution evidence and commit](04-test.md#ad-b3c-sonar-001). These are reviewer findings. No Sonar issue list exists.

| Priority | Area | Evidence and next owner |
|---|---|---|
| Release blocker | quality/compose.sonar.yaml and host | Below required kernel map count with limited Windows headroom. Participant to provide a compatible authorized Docker environment. Then run both scans, check period against blame and Git, inspect actual gate and all hotspots, fix verified findings and rerun. No automatic acceptance for missing metrics. |
| Medium, addressed locally | sonar-project.properties and quality/prepare-sonar.ps1 | Windows XML root and frontend-relative LCOV paths could fail in Linux. Normalized copies now match tracked paths with identical counts. Source scope includes db, migrations, workers and UI. Release owner must verify server imports, including absent line data. |
| Medium, follow-up | backend/storage/history.py, auth/admin.py and storage/schema.py | Disposable EXPLAIN ANALYZE on 53 runs returned 50 audit rows via backward ix_audit_retention in 0.107 ms and 51 history rows in 0.375 ms using revision index, tiny runs table scan and sort. Query selects representative keys and includes fixture lookup. No evidence for a new index at this size. Backend owner to measure high offsets, larger skewed histories and concurrent admin resets before tuning. |
| Medium, partial | backend/storage/database.py, auth/domain.py and tests/storage/verify.ps1 | Pool defaults to four, no overflow, five-second wait, bounded statement and lock waits. Request authorization and result storage use separate transactions around IPC. Hashing during admin serialization still warrants profiling. New idle API stop returned 0 within 15 s and restart remained locked. Sustained in-flight shutdown and cancellation still need testing. |
| Medium, open | Dockerfile, db/Dockerfile and quality/package.json | Application frontend has a lock, Python shared constraints and workflow action pins exist. Application base tags, apt and lint transitive dependencies remain mutable. Release owner to verify tool lock, image provenance, dependency advisories and clean build before release. Sonar images alone are pinned here. |
| Low, partial | frontend/style.css and ui.tsx | Sign-in labels, tab order, outlines and width passed the automated sample. Participant still needs zoom, contrast, screen reader and signed-in long-name checks. |

### Participant checklist still open

Use http://127.0.0.1:8000/ with private accounts and disposable fixtures. Confirm current role mappings before testing.

- [ ] Admin manages roles, users and membership. Inspect actor, outcome and time in audit. Archive blocks Send even for Admin, restore re-enables eligibility.
- [ ] Developer and Tester each see only assigned projects. Check one permitted sample execution and reload history. Verify management denial and default Developer-only import versus Tester denial through supported APIs.
- [ ] Viewer sees authorized history but cannot Send or administer. Verify a custom role loses access after revocation, including cached views and a project switch.
- [ ] All roles check password change, expiry and logout, keyboard focus and narrow layouts. Record approval separately. Do not merge or start the shell branch until outstanding gates pass.

## AD-B3C-SONAR-CLOUD-002

2027-01-02 IST · Codex IDE, model unknown. Base 0d0bb1a. [Test results](04-test.md#ad-b3c-sonar-cloud-002). No Cloud analyzer findings available to classify.

- High, release hold. Verify main scope, current PR revision, Cloud binding, actual gate, hotspot decisions, imported measures and missing conditions before release. Participant approval required for any bootstrap or push.
- Medium, quality/prepare-sonar.ps1. CI-style pytest-cov emitted two roots and stripped paths. The old local-only mapping rejected these files. Added unique tracked-path resolution and negative checks. Linux artifact import remains unverified.
- Workflow review. Same-repository owner PRs and main pushes only. Secret scoped to the official scan step, no PR-target execution or write permissions. Review branch write access. Testing the explicit head aligns reports with Sonar and leaves latest-main integration verification separate. Local fallback retained. No application code or prototype changes.
