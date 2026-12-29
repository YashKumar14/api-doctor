# Plan — P1 architecture draft

2026-12-29 IST. Codex with IDE context and PowerShell. Exact displayed model and IDE host unknown.

User prompt: “Read AGENTS.md and complete the next pending task in PROGRESS.md.”

Started on clean main at 447c660. Read the project instructions, goals, plan, progress, approved requirements and evidence index. U2 approval was already recorded. Used terminal editing to draft [architecture](../docs/architecture.md), update [progress](../PROGRESS.md) and link this record from the index.

Manual review mapped the seven stories to execution, import, generation, checks, diagnosis, comparison and repeatable demo tests. Proposed an isolated ASGI worker over a local socket, immutable case revisions and separate transport and assertion outcomes. No new participant approval recorded.

Checks: git diff --check for tracked edits and PowerShell checks for local Markdown links, trailing whitespace, 12 route rows and seven ER relationships. Documentation checks passed. No application code, runtime tests, diagram rendering, live model calls or deployment. Container isolation and timing remain unverified until Build. No P1 commit or PR.

Next: participant review before B1. Live model, budget and hosting deferred.
