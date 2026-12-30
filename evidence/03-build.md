# Build — B1 in progress

2026-12-30 IST. Codex with IDE workspace context and PowerShell. Exact displayed model and IDE host unknown. Started at clean main 5ef6a68. Prompt: “Read AGENTS.md and complete the next pending task in PROGRESS.md.”

Read repository guidance and approved P2 gates. Used terminal editing, dependency installation, local tests and static review. Added React/TypeScript/Vite/Tailwind UI, FastAPI in-memory seed and runs, bounded IPC, isolated fixture worker design, Docker Compose and Windows verification script. See [setup](../README.md). No new participant approval, commit, PR or CI result.

## Local results

- Initial sandbox blocked ensurepip, npm cache access, esbuild spawning and pytest temporary directories. Retried with approved permissions. npm initially failed with edgesOut. npm.cmd --prefix frontend install --legacy-peer-deps --no-audit --no-fund --save-dev @testing-library/dom@10 succeeded. Python setup used python -m venv .venv and .venv\Scripts\python -m pip install -q -r requirements-dev.txt --retries 1.
- npm.cmd --prefix frontend run lint passed. npm.cmd --prefix frontend run build passed (29 modules). npm.cmd --prefix frontend test passed 2 tests with simulated API responses.
- .venv\Scripts\ruff check backend demo-api tests passed after fixes. .venv\Scripts\python -m compileall -q backend demo-api tests emitted no errors.
- .venv\Scripts\python -m pytest -q passed 8 tests. Starlette warned about HTTPX TestClient deprecation. Tests include real in-process fixture invocation with simulated IPC, closed gate, worker ID change, transport failure, capacity, framing, request rejection and static Compose YAML checks.
- PowerShell Parser.ParseFile on verify.ps1 returned zero syntax errors. docker version and docker compose config failed because docker was not found. No Docker Desktop installation found in usual locations. No image build, real socket permissions, seccomp denial, worker recovery, browser smoke test or full end-to-end run verified. No live AI calls.

Next: verify on Docker Desktop for Windows using the README sequence, record the real results and review the diff before closing B1. Send remains locked without verification.
