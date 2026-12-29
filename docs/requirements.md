# Requirements — draft for Codex review

## Audience and users
Full-stack/backend developers and QA engineers testing REST APIs, especially those diagnosing failures against an OpenAPI contract.

## User stories and acceptance criteria
| Story | Acceptance criterion |
|---|---|
| Execute a request | Choose method, URL/path, headers and JSON payload for an approved demo endpoint; show status, response and measured latency; show structured timeout/error on failure. |
| Import a contract | Upload supported OpenAPI JSON/YAML; list operations with method/path; reject invalid document, unsupported references and unsafe inputs without external fetches. |
| Generate tests | For a supported endpoint, use its schema to generate editable positive, negative and boundary cases with expected assertions; validate the output before saving. |
| Run tests | Evaluate status, schema, field and latency checks in deterministic code; return per-assertion pass/fail and observed evidence, even without AI. |
| Debug failures | Present sanitized failure data and relevant spec snippets; distinguish observed mismatch, plausible causes and suggested next steps. Never claim an unobserved root cause is verified. |
| Track regressions | Save runs and compare equivalent test cases with prior baseline; highlight status/schema/assertion changes and export summary. |
| Demo | Synthetic API includes reproducible passing and failing examples; instructions show end-to-end flow from import to comparison. |

## Non-functional requirements
- Restrict target execution to an allowlisted demo API initially; prevent SSRF through network enforcement and destination validation, including redirects, DNS changes, and private/metadata destinations.
- Bound request time, concurrency and response size. Reject unsafe inputs and redact secrets before persistence/AI.
- Validate AI output against schemas and never treat response/spec text as instructions. Provide deterministic fallback if model is unavailable.
- Keep UI accessible, show useful validation and error states, and distinguish AI-generated suggestions.
- Reproducible setup, migrations, API documentation and tests; use synthetic fixtures and mock LLM responses in CI.

## Proposed data entities
Project, specification/endpoint, test case, run, assertion result, optional analysis. Final schema and relationships belong to Plan stage.

## Success metrics for the demo
- Reproduce at least one passing and one failing assertion; no false pass on deliberately broken fixture.
- Demonstrate a generated test case editable before execution.
- Demonstrate a regression compared to a stored baseline.
- Verify clean-clone instructions and automated core workflow tests.
- Demonstrate rejected unsafe destination and secret redaction.
No performance or accuracy benchmarks are claimed until measured.

## Decisions to confirm
- Whether the first release supports one project or multiple projects.
- Supported OpenAPI version subset and reference handling.
- Model/provider configuration, spending cap, and offline/mocked demo behavior.
- Persistence retention, report format and deployment environment.
- Whether optional RAG/function calling/MCP fits after MVP.

## Next task (U1)
Codex should review this draft, identify missing or conflicting requirements, propose pragmatic defaults with trade-offs, and request participant approval for material choices. Record actual session evidence. No implementation in Understand.
