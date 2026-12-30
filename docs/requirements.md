# API Doctor MVP requirements — approved

Backend and full-stack developers and QA engineers need to reproduce REST failures, check an OpenAPI contract and spot regressions. The public demo uses synthetic data and approved operations only. The participant approved the six MVP defaults in U2 after the Codex requirements review.

## User stories and acceptance checks

| ID | As a developer or tester, I want to… | Observable acceptance checks |
|---|---|---|
| U1.1 | Send a request to reproduce a problem | Select an approved method and path, edit parameters, permitted headers and JSON, then send. Show HTTP status, sanitized body and elapsed milliseconds from dispatch through body read. A 404 is an HTTP response. A timeout or connection failure shows its category and elapsed time with no invented status. |
| U1.2 | Import a contract to find an operation | Equivalent JSON and YAML fixtures list the same method/path pairs. Resolve supported local schemas. Reject malformed, unsupported or oversized documents with a location or reason, no partial import and zero external fetches. Imported server URLs never change the target. |
| U1.3 | Generate tests I can inspect and edit | For an integer with minimum 1 and documented 200/400 responses, propose at least one valid, invalid and boundary input (e.g. 2, 0 and 1) with expected checks. Label generated cases, allow edits and discard, and validate structure and target before saving and again before running. Preserve intentional invalid inputs. No request runs until explicit user action. |
| U1.4 | Know exactly why a test passed or failed | Without AI, report expected and sanitized actual values and a verdict for each check. Test exact status, response schema for the returned status, JSON field equality and elapsed time ≤ threshold. Missing fields, invalid JSON for a JSON check and missing required schema properties fail. A run passes only with at least one check and all checks passing. Execution errors are distinct from assertion failures and never pass. |
| U1.5 | Investigate a failure | Show the failing check and relevant sanitized contract excerpt. Label AI hypotheses separately from observations and provide a concrete next check. On unavailable or invalid model output, retain deterministic evidence and manual editing. Analysis cannot change verdicts or execute requests. |
| U1.6 | Detect and share a regression | Reload saved results after restart. Compare two runs of the same unchanged case, operation and contract against a selected baseline. Flag pass-to-fail transitions and show status, schema and per-check changes. Mark edited definitions incomparable. Export sanitized run identifiers, verdicts and differences matching the view. |
| U1.7 | Repeat the demo from a clean clone | Follow documented setup and migrations, import the fixture, generate and edit a case, run it and save a passing baseline. Switch the synthetic fixture to omit a required field. Rerun unchanged, verify schema failure, inspect diagnosis, compare and export. Reset and repeat without live credentials. |

| U1.8 | Authenticate and access permitted project features | Log in with a provisioned account, refresh and log out; reject invalid/revoked sessions and unauthorized requests. Only Admin can manage users, roles, supported permissions, projects and assignments through admin UI and protected APIs; verify every non-admin role is denied direct administrative calls. Test administrator, developer, tester and viewer privileges, cross-project object denial, membership changes, audit redaction and safe bootstrap. See [auth design](auth-design.md). |

| U1.9 | Manage multiple projects and scoped access | Admin creates, edits and archives/restores projects and assigns members with different roles per project. Non-admin lists only assigned projects; test nested resource, export and comparison denial across project boundaries. Archived projects retain history but reject new mutations/executions. No hard deletion. |

## Risks and release checks

- **Unintended network access.** Restrict execution by operation and destination at dispatch and through network policy. Block arbitrary hosts, private, link-local and metadata addresses, DNS changes to forbidden addresses and redirects. Verify no forbidden connection occurs, including from imported references. A local container on a private network needs a compatible isolation design before execution is enabled.
- **Resource exhaustion.** Bound parsing, reference expansion, request duration, response bytes, concurrency and rate. Test each limit at and beyond its boundary. Reject excess work with a clear error and never evaluate truncated data as a pass.
- **Data exposure.** Use synthetic fixtures and placeholder configuration. Seed markers in authorization headers, cookies, query values, sensitive JSON fields and spec examples. Verify absence from logs, stored records, exports, model inputs and displayed evidence, including error paths. Omit content that cannot be safely sanitized.
- **Untrusted content.** Treat specs, bodies and model output as data. Test instruction-like text and malformed generated cases. Reject invalid output before saving or executing and render text without executing markup.
- **Usability and reproducibility.** Complete the demo by keyboard with labeled controls, visible focus and text errors and verdicts. Document API behavior and setup. CI must run automated core workflow and rejection tests with mocked model calls and no live keys.

## Auth scope extension — participant approved 2026-12-30

Expand the local MVP to multiple projects and authenticated users. One global Admin administers all users, roles, projects and assignments and can access all projects; Developer, Tester, Viewer and custom project roles are assigned per project. Seed one sample project but allow Admin to create more. Administrator provisioning instead of unrestricted public registration, JWT access tokens with rotating opaque refresh sessions, dynamic database-backed RBAC and audit logs. No public hosting, multi-tenant SaaS, paid service or arbitrary targets. See [B3a-auth](auth-design.md), which supersedes the single-operator and single-project assumptions. Keep all prior execution/disclosure limits and approvals; finish auth verification before exposing the persistent APIs.

## U2 — approved MVP defaults

| Topic | Approved default | Trade-off or unresolved question |
|---|---|---|
| Scope | Multiple local projects, synthetic fixtures only; authenticated project membership and Admin management added by the later auth extension. Defer vector retrieval, function calling, MCP and orchestration. | Direct operation lookup keeps the demo small. No load testing, multi-tenancy, arbitrary proxying or production changes. |
| Contract | OpenAPI 3.0.x JSON/YAML, GET and POST, JSON bodies, basic objects, arrays, scalar types, required fields, enums and numeric bounds. Only acyclic local schema references under components/schemas. Reject unsupported constructs explicitly. | Excludes 3.1, composed schemas and recursive models. Confirm fixture coverage before Plan. |
| Limits | 1 MiB each for spec and decoded response, 64 KiB request body, 5 seconds total per request, 2 concurrent executions and 30 starts per minute per demo instance. Cap nesting at 32 and expanded schema nodes at 10,000. | Conservative proposals for small fixtures. Shared limits can delay other users. No performance measurement yet. |
| AI and cost | Default to labeled mock output. Allow opt-in OpenAI generation and diagnosis with validated structured output. Keep live spending at zero until a model and enforceable budget are approved. | Mock runs verify workflow only. Confirm live model and cap separately before enabling. |
| History and export | Retain sanitized local runs in PostgreSQL until manual reset and export JSON. | Reset loses baselines. Public history isolation and expiry need approval before hosting. |
| Delivery | Reproducible Docker Compose release first. Defer public hosting. | Plan must resolve demo network isolation and verify release requirements before shipping. |

Architecture, API contracts and relationships among project, specification, operation, case, run, assertion result and optional analysis belong to Plan after approval.

The approved defaults do not authorize paid AI calls or public hosting. The Plan stage must resolve the implementation details and document a safe synthetic demo transport and isolation approach, with no user-controlled destinations.
