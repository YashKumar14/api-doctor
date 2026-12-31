# API Doctor

Local authenticated workspace for synthetic API checks. PostgreSQL, a signing key and verified workers are required for Send. See the [HTTP contract](docs/api.md). No live AI or public hosting.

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

The lint script checks TypeScript. For host coverage, Docker integration and browser commands see [B3c verification](evidence/03-build.md#b3c-verification). Use the stack below to run the UI.

## Offline contract parser (B2)

With `backend` on the Python import path, call `contracts.parse_contract(raw_bytes, media_type)` with UTF-8 `application/json` or `application/yaml`. The caller must bound any upload before buffering it. The function returns a tuple only after validating the entire document or raises `ContractError`. Treat pointer segments as untrusted data. The scoped specs route uses this parser. Upload cannot authorize execution.

The supported subset uses literal GET/POST paths, optional POST JSON bodies, exact response statuses, objects, required properties, arrays, scalar enums and inclusive numeric bounds. Quote YAML strings that resemble numbers or booleans. Only GET /items/1 maps to the fixture. This identity does not unlock Send.

Limits are 1 MiB, 32 nested containers, 32 schema levels including reference hops and 10,000 expanded schema nodes. Each definition and each operation schema is a root. Each reference counts the target subtree again. Server URLs, examples, descriptions and extensions are discarded.

After the Python setup above, the focused PowerShell command is `.venv\Scripts\python -m pytest -q tests/test_contracts.py`. Docker is unnecessary for this suite.

## Docker transport

The API uses a dedicated bridge because Docker Desktop suppressed port publication on the internal-only network. Only 127.0.0.1:8000 is published. The API binds its listener before applying and verifying the same seccomp filter used by the workers. New IP sockets are denied before Uvicorn starts. Workers retain network_mode none and communicate only over Unix sockets. If upgrading an older B1 stack, stop it with docker compose down before rebuilding to recreate the network. This clears in-memory runs.

## B3b storage

[Implementation and recovery notes](docs/storage.md) cover the database boundary and limitations. Use PowerShell 7 at the repository root, Docker Desktop with Linux containers and the local desktop-linux context. Install development dependencies as above. To run the scoped checks:

~~~powershell
.venv\Scripts\python -m mypy --platform linux --strict --follow-imports=silent backend/storage backend/auth backend/api.py
.venv\Scripts\alembic -c backend/alembic.ini upgrade head --sql
.\tests\storage\verify.ps1
~~~

The verifier creates a uniquely named **disposable** stack with no published ports, tests migration, synthetic bootstrap, persistence, backup/restore and destructive downgrade there, then removes that project's volumes on success. An initial readiness refusal before bootstrap is expected. Failed runs leave the printed project for inspection. Never point the downgrade or test fixtures at an existing database.

### Initialize a persistent local database

This is a separate operator workflow. Do not run the synthetic test bootstrap on this stack. Choose your own first Admin username and password at the interactive prompts. There is no default account. Use a dedicated trusted Docker installation.

~~~powershell
$privateDir = Join-Path $env:LOCALAPPDATA "API-Doctor"
New-Item -ItemType Directory -Force $privateDir | Out-Null
$env:DOCTOR_KEY_FILE = Join-Path $privateDir "jwt"
$key = [IO.File]::Open($env:DOCTOR_KEY_FILE, "CreateNew", "Write")
try { $key.Write([Security.Cryptography.RandomNumberGenerator]::GetBytes(32)) } finally { $key.Dispose() }

$stack = @('compose','-f','compose.yaml','-f','compose.storage.yaml')
docker @stack up -d --build --wait postgres
docker @stack run --rm --build migrate
docker @stack run --rm --build bootstrap
docker @stack run --rm --build store
~~~

Stop on any failed command. The migration runs once per schema upgrade. Bootstrap only initializes an empty account store. A second invocation leaves credentials and history unchanged. For subsequent starts, start PostgreSQL and run the store check. Generate the key only once. In a new terminal restore the privateDir, DOCTOR_KEY_FILE and stack variables before running Compose. Protect the binary file like a password. Prefer a private folder outside synchronized workspaces and set DOCTOR_KEY_FILE to that absolute file path for Compose. Never commit or upload it. Back up existing databases before migrating.

~~~powershell
docker @stack up -d --build api
.\verify.ps1
~~~

Use the default Compose project for these commands. The verifier restarts both workers deliberately, verifies denied IP sockets, IPC permissions and new boot IDs, then unlocks the current pair. Repeat after worker changes. Open http://127.0.0.1:8000 and sign in. Send runs the seeded GET /items/1 and saves its result. Latency includes local fixture execution and IPC. Use Users to create an account, then Projects to assign a role. Admin is global. Disable accounts or archive projects to retain history. Stop with docker @stack down and preserve the volumes.

## B3c review and operations

Review the [permission matrix](docs/auth-design.md#roles-and-permission-model--revised-with-participant-approval), [maintenance policy](docs/storage.md#b3c-maintenance) and [verification checklist](evidence/04-test.md). Use migration head 0003 with this build. Back up before upgrading. Keep Send locked until the existing worker verification succeeds.

This build supports one local API process on a trusted loopback host. Login and own-password verification share six attempts per account and 30 total per rolling minute, with two concurrent hash operations per process. The separate execution pool admits 30 starts per minute and two concurrent jobs. Neither counter survives restart or coordinates replicas. Refresh and management calls have no equivalent distributed abuse protection. Do not scale out without shared admission, rate limits, trusted proxy rules and a reviewed worker allocation design.

The HTTP cookie exception is local only. Cookies are not port-isolated. Do not run this application alongside untrusted services sharing the hostname. A future deployment requires HTTPS throughout the browser session, Secure on refresh cookie creation and clearing, HttpOnly, SameSite Strict, host-only scope, exact HTTPS Origin and Host validation, protected key storage and an independent deployment review. A TLS proxy alone does not change these application settings. No public deployment is configured.
