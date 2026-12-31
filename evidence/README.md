# Codex evidence pack

This directory tracks genuine Build with Codex lifecycle evidence. The setup documents were drafted through ChatGPT and written to GitHub; they do not prove a Codex VS Code session. Record the actual sessions as they occur.

| Stage | Planned file | Status |
|---|---|---|
| Understand | [01-understand.md](01-understand.md) | U1 recorded, U2 approved |
| Plan | [02-plan.md](02-plan.md) | P1 recorded and participant approved |
| Build | [03-build.md](03-build.md) | B1/B2 verified. [B3b storage verified](03-build.md#b3b-storage-verification), approved. [B3c verification](03-build.md#b3c-verification) ready for review. [Independent U1.5 diagnosis](03-build.md#independent-u15-diagnosis) in progress. |
| Test | [04-test.md](04-test.md) | U1.5 hosted tests passed at d7469a3. Runtime gates pending |
| Review | [05-review.md](05-review.md) | Static findings recorded |
| Document | [06-document.md](06-document.md) | B3c notes and [U1.5 integration plan](../docs/diagnosis-integration.md) |
| Ship | [07-ship.md](07-ship.md) | Blocked |
| Automate | [08-automate.md](08-automate.md) | Workflow configured, verification pending |

## Record template
- Date / stage / task ID
- Goal and input context
- Codex interface and exact displayed model (unknown if not available)
- Capability actually used (e.g. IDE edit, terminal, review)
- Actual prompt or sanitized transcript/summary
- Output and changes
- Participant decisions and corrections
- Checks performed, commands and real results; unresolved blockers
- Related commit SHA, PR, issue, CI run or sanitized screenshot link
- Next step

Capture evidence when the work occurs. Sanitise any secrets or private data; never backdate, invent transcripts, models, test results or usage. Keep the published evidence accessible with the release. Update this index as stages are genuinely completed.
