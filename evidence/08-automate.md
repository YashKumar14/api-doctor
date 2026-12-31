# Automate — B3c, 2026-12-31 IST

Codex authored [GitHub Actions checks](../.github/workflows/quality.yml) with read-only contents, no persisted checkout credentials, no deployment and no merge action. PR and manual triggers run Python checks, offline DDL, ESLint, strict TypeScript, Vitest, build and unit coverage artifact upload. ESLint uses a separate pinned direct tool manifest because the frontend lint script is TypeScript only. Transitive tooling lock generation is deferred to the personal machine.

The workflow does not certify Docker Desktop, Playwright, combined coverage or SonarQube. Keep those gates manual. Require the quality job on main through repository protections before relying on it to block merges. Protection settings were not changed. Check the latest commit's Actions page and record the result. See [commands](04-test.md). Never expose local scanner credentials to untrusted PR code.
