# Plan — P1 architecture draft

2026-12-29 IST. Codex with IDE context and PowerShell. Exact displayed model and IDE host unknown.

User prompt: “Read AGENTS.md and complete the next pending task in PROGRESS.md.”

Started on clean main at 447c660. Read the project instructions, goals, plan, progress, approved requirements and evidence index. U2 approval was already recorded. Used terminal editing to draft [architecture](../docs/architecture.md), update [progress](../PROGRESS.md) and link this record from the index.

Manual review mapped the seven stories to execution, import, generation, checks, diagnosis, comparison and repeatable demo tests. Proposed an isolated ASGI worker over a local socket, immutable case revisions and separate transport and assertion outcomes. No new participant approval recorded.

Checks: git diff --check for tracked edits and PowerShell checks for local Markdown links, trailing whitespace, 12 route rows and seven ER relationships. Documentation checks passed. No application code, runtime tests, diagram rendering, live model calls or deployment. Container isolation and timing remain unverified until Build. No P1 commit or PR.

Next: participant review before B1. Live model, budget and hosting deferred.

## Participant architecture approval — 2026-12-30 IST

- P1 documentation was committed in [aab735f](https://github.com/YashKumar14/api-doctor/commit/aab735f9a00497a88155995176230efc068cd94a) after the session described above. The approved architecture blob was checked against that commit and had not changed.
- Participant authorized approval and commit via ChatGPT, and confirmed proceeding directly after the scheduled attempt did not write the approval.
- Approved with two conditions: verify fail-closed isolated worker compatibility on Docker Desktop for Windows before enabling execution, and label latency as local synthetic fixture execution plus IPC rather than external network latency.
- This is a ChatGPT coordination/approval record, not a new Codex IDE session. No code or runtime tests were run. Live model/budget and public hosting remain deferred.
- Next: B1 scaffold, one synthetic request and isolation gates. Record genuine Build evidence.

## AD-V10-PLAN-001

2027-01-02 IST · Codex, IDE context, PowerShell. Exact model and IDE version unknown. [Plan and acceptance tests](../docs/v10-plan.md). Office laptop, static inspection only.

- Local refs from `git branch -avv` and `git rev-parse HEAD origin/feature/b4-diagnosis` were B3c 33038ab87390c4a0d4b3d68a867f9b030033b941 and B4 a0b394bddd1846a0c448f401fd338e09eb980c20. `git merge-base HEAD origin/feature/b4-diagnosis` returned 3484235e08b9d1728538186aa9d5f9c4677ece27. `git rev-list --left-right --count HEAD...origin/feature/b4-diagnosis` returned 9 and 3. Reviewed branch diffs and B4 integration proposal locally. Hosted state unverified.
- `git status --short -uall` initially showed only the untracked prototype with a doubled extension, since renamed to [api-doctor-v10.html](../docs/design/api-doctor-v10.html). Loaded complete source as UTF-8. Inspected styles and breakpoints (1–13), preview state and permissions (15–28), contracts and execution (29–58), editor and run tabs (59–72), screens (73–87), navigation, dialogs, validation, actions and listeners (88–113). No browser rendering or JS execution. `Get-FileHash docs/design/*` returned unchanged SHA-256 5CD87038DF84070CECB8E0AD45D7EF30CD8EF4D8CFD88656B17591AC93BF966A before and after planning.
- Compared repository instructions, goals, progress, plans and docs with frontend Query, management and Lab code, authorization routes, storage constraints and B4 provider. No implementation, installation, Docker, runtime tests or SonarQube. Participant review and exact-head B3c acceptance remain pending. No merge, commit or push.
- Static diff review. `git diff --check` returned 0. `git diff --no-index --check -- /dev/null docs/v10-plan.md` returned 1 for the added file with no whitespace errors and a Git line-ending conversion warning. `rg "^### V10" docs/v10-plan.md` listed V10.1 through V10.9.
