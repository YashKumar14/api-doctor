# API Doctor

B1 local scaffold for one synthetic GET /items/1. Send starts locked. Windows Docker Desktop verification passed on 2026-12-31. Verify each new stack before use. No live AI, credentials, hosting or PostgreSQL. Runs are kept in API memory until restart.

## Local development

Use PowerShell at the repository root with Python 3.13 and Node 24.

~~~powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
npm.cmd --prefix frontend ci --legacy-peer-deps
.venv\Scripts\ruff check backend demo-api tests
.venv\Scripts\python -m pytest -q
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
~~~

For a locked preview, serve the built UI and API together from the frontend directory. Rebuild after UI edits.

~~~powershell
Push-Location frontend
..\.venv\Scripts\python -m uvicorn api:app --app-dir ../backend --host 127.0.0.1 --port 8000 --no-access-log
Pop-Location
~~~

Open http://127.0.0.1:8000 and stop with Ctrl+C. The lint script typechecks TypeScript. Tests substitute the worker connection and do not certify isolation.

## Windows isolation and smoke test

Stop the preview. Use Docker Desktop for Windows in Linux container mode, the local desktop-linux context without DOCKER_HOST, and PowerShell 7. Run only against this disposable demo. The verifier deliberately kills and starts both project workers in sequence.

~~~powershell
docker compose config
docker compose up --build -d
.\verify.ps1
~~~

The verifier first confirms a locked POST returns 503. It then checks both socket owners and modes (UID 10001, 0600), network mode, worker probes for denied IPv4/IPv6 creation and fresh boot IDs after recovery. It enables the current pair in API temporary storage and submits one seeded request. Expect status 200 and body {"id":1,"quantity":2}. Reload the page and select Send to repeat. An unchecked response has no assertions. **Latency measures local synthetic fixture execution plus IPC**, excluding browser round trips and external network latency.

If verification fails, leave Send locked. Inspect with docker compose logs first second api and repeat verification after resolving the cause or restarting workers. No TCP fallback. Stop with docker compose down. See [build evidence](evidence/03-build.md) for checks actually run.

## Offline contract parser (B2)

With `backend` on the Python import path, call `contracts.parse_contract(raw_bytes, media_type)` with UTF-8 `application/json` or `application/yaml`. The caller must bound any upload before buffering it. The function returns a tuple only after validating the entire document or raises `ContractError`. Treat pointer segments as untrusted data. No upload endpoint, persistence or dispatch is wired in.

The supported subset uses literal GET/POST paths, optional POST JSON bodies, exact response statuses, objects, required properties, arrays, scalar enums and inclusive numeric bounds. Quote YAML strings that resemble numbers or booleans. Only GET /items/1 maps to the fixture. This identity does not unlock Send.

Limits are 1 MiB, 32 nested containers, 32 schema levels including reference hops and 10,000 expanded schema nodes. Each definition and each operation schema is a root. Each reference counts the target subtree again. Server URLs, examples, descriptions and extensions are discarded.

After the Python setup above, the focused PowerShell command is `.venv\Scripts\python -m pytest -q tests/test_contracts.py`. Docker is unnecessary for this suite.

## Docker transport

The API uses a dedicated bridge because Docker Desktop suppressed port publication on the internal-only network. Only 127.0.0.1:8000 is published. The API binds its listener before applying and verifying the same seccomp filter used by the workers. New IP sockets are denied before Uvicorn starts. Workers retain network_mode none and communicate only over Unix sockets. If upgrading an older B1 stack, stop it with docker compose down before rebuilding to recreate the network. This clears in-memory runs.
