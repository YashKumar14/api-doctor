# B3b local storage

Use the [README commands](../README.md#b3b-storage) from the repository root. The default demo remains usable without a database. The optional overlay checks storage at startup. No endpoint queries or mutates these tables. B3c must supply a verified session principal, enforce current permissions on every request, and verify authorization before any route switches to persistence.

## Transport and trust

PostgreSQL 17 runs as postgres with no network, no published port, no TCP listener and peer authentication. The dedicated volume carries its Unix socket. The database container maps numeric peer UIDs to local account names. Keep the Docker host and anyone allowed to launch containers or mount volumes inside the trust boundary. This design assumes local Docker Desktop Linux containers with compatible UID mapping.

| Peer | Purpose |
|---|---|
| 10002 doctor_owner | Alembic DDL, seed and grants. Use one migration job at a time. |
| 10003 doctor_boot | Interactive initialization. No HTTP server or credential reads. |
| 10001 doctor_app | Scoped application data and narrow grants. Cannot read password hashes, create global Admin assignments, change project slugs or rewrite history. |

The workers also use UID 10001 but have separate IPC volumes and no database mount. The API first binds the loopback-published listener, denies new IP sockets, verifies denial, then checks the migration head, Unix peer and bootstrap seed before serving. A failed preflight stops startup. The B1 execution gate independently requires verified worker boots. There is no TCP database fallback, password file, environment secret or need for an API key. The connection settings live in backend/storage/database.py. Runtime writes use one short async session per transaction, bounded pool and timeouts. Exceptions crossing the storage boundary omit SQL diagnostics.

## State and responsibilities

- SQLAlchemy Core metadata describes the [domain schema](database-design.md) and [identity extension](auth-design.md). Alembic 0001 carries frozen DDL, grants and stable role, permission and project IDs. The Alembic version table is additional bookkeeping. Migrations never run from the HTTP process.
- Bootstrap accepts a normalized ASCII username and 15–128 character password using an interactive hidden prompt. Argon2id runs outside the transaction. A transaction advisory lock serializes first creation. User, reserved assignment, sample specification, operation, case, revision and audit commit together. Repeating initialization verifies the existing seed without replacing credentials. Retain operator credentials securely. There is no login or password recovery feature yet.
- Projects and domain repositories take internal actor and project IDs. These are trusted service inputs only. Active Admin is global. Other users require membership and the supported project permission. Joined queries follow ownership through the immutable parents. Project share locks serialize writes against archive changes. Global grants are protected by scope constraints and a reserved-grant trigger. Database roles are service identities, not end-user row-level policies.
- Storage services parse contracts before opening transactions, lock case rows before appending revisions, and record final runs separately. An uncertain write carries the preallocated run ID for reconciliation. No automatic redispatch occurs. A crash before commit can lose history. Existing B1 memory is never backfilled.
- Only reviewed synthetic /items and /items/1 paths and the narrow vocabulary in codec.py can be persisted. B2 remains broader. Schema references become checked backward node indices. Bodies preserve omitted versus explicit null. Check order is immutable. Comparison distinguishes verdict changes, safely comparable value changes, missing fields, withheld values and unevaluated checks. Display and export use the same projection. Latency uses integer microseconds rounded up and measures local execution plus IPC.
- B3b does not add live diagnosis, HTTP execution of stored revisions, JWTs, session rotation, account-management routes or UI. Recheck archive and membership at future dispatch and disclosure boundaries. Worker admission remains global.

## Recovery and verification

The volume contains private credential hashes and history. Stop writers before maintenance. Keep an access-controlled, encrypted backup outside the repository and record the migration and application revisions. For a local backup with the README stack variable and a presecured destination, use:

~~~powershell
docker @stack exec -T postgres sh -ec 'umask 077; pg_dump -Fc -f /tmp/doctor.dump doctor'
docker @stack cp postgres:/tmp/doctor.dump "$BackupDirectory/doctor.dump"
~~~

Verify a restore in a fresh isolated stack with the same peer roles and an empty target database owned by doctor_owner. Use pg_restore with exit-on-error, verify head and record counts, run the store check, then switch only after review. Keep the prior volume and compatible application until recovery is confirmed. The temporary server copy remains inside the database container until removed. Never drop, downgrade or reset a real deployment as a recovery shortcut.

The disposable verification script exercises a separate fresh database, an independent restored database, rollback on failed writes, restart durability and destructive downgrade/re-upgrade. It creates random synthetic credentials in memory and retains no usable login. Its Linux-only integration suite runs via pytest in a network-disabled test image. The Windows host suite remains independent. SonarQube analysis and actual new-code quality gates remain separate release checks.
