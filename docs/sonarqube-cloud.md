# SonarQube Cloud on GitHub Actions

[Dashboard](https://sonarcloud.io/dashboard?id=yash14-analysis) · [PR #1 view](https://sonarcloud.io/dashboard?id=yash14-analysis&pullRequest=1) · [Workflow](../.github/workflows/quality.yml)

## Setup

Use the public OSS organization and GitHub binding for YashKumar14/api-doctor. The [OSS plan](https://docs.sonarsource.com/sonarqube-cloud/administering-sonarcloud/managing-subscription/subscription-plans#oss-plan) includes public branch and PR analysis. Keep the project on sonarcloud.io. Confirm GitHub Actions analysis is selected and automatic analysis is off before running CI. No local server, extra workflow, paid tier or trial is needed.

In GitHub Settings → Secrets and variables → Actions, verify these repository entries.

| Kind | Name | Required configuration |
|---|---|---|
| Variable | SONAR_ORGANIZATION | yash14-projects |
| Variable | SONAR_PROJECT_KEY | yash14-analysis |
| Secret | SONAR_TOKEN | Existing private analysis credential with Execute Analysis permission |

Never copy credentials into files, chat, action inputs or logs. No GitHub PAT is needed. The two variables are checked against the public binding before passing them as scanner arguments. The scanner alone receives the secret in its environment. Keep write access restricted and review changes to workflows and scanner settings. Repository writers can change workflow definitions. Review any existing token permissions and use the smallest available scope.

## Baseline and trust

1. Check main in Cloud Activity. Record analysis ID, revision and source scope against the current GitHub main SHA. Verify inclusion of backend, demo-api, frontend and db, including migrations and worker. A prior automatic analysis may have no coverage. Record gaps explicitly.
2. If no comparable analysis exists, use the separately reviewed source-only baseline patch on a dedicated branch from verified main. Proposed PR title is “ci: establish the SonarQube Cloud main baseline”. It adds only quality.yml and sonar-project.properties. It triggers on push to main after an authorized protected merge. It requires no B3c tools, does not submit coverage and cannot certify coverage. Confirm branch protection and any required checks before opening. Do not bypass protections. Confirm the resulting main SHA and completed analysis before relying on PR results. Reconcile the two added files with the full B3c versions in review. Never publish the feature as main.
3. The full workflow runs checks once per main push or PR update, and on manual dispatch. The dependent scan runs on main pushes or same-repository PRs opened and triggered by the personal repository owner. Forks, Dependabot, other authors and manual dispatch do not receive the scan step. A skipped scan is unresolved. Keep draft status during verification.
4. The quality job checks out the PR head explicitly so its reports match the scan. This changes PR testing from the synthetic merge commit to the head. Check integration with the latest main separately before merging. The scanner uses full history and GitHub PR detection. Verify the target branch and exact head in Cloud. Never grant a fork access to secrets to force a scan.

## Reports and gate

The existing quality job uploads unit-coverage for five days. The fresh scanner runner downloads only that run's artifact outside the checkout, runs the mapper checks and resolves the reports against tracked files. Python XML may use separate backend and demo-api roots. LCOV file entries may be frontend-relative. The mapper rewrites paths only. Scanner arguments override the local project key and report paths. Keep the [local fallback](sonarqube-local.md) independent. Its combined PostgreSQL metrics do not describe hosted unit coverage.

To validate a downloaded artifact extracted to a directory with coverage.xml and frontend/coverage/lcov.info, run from the repository root using PowerShell 7.

~~~powershell
pwsh -NoProfile -File quality/test-prepare-sonar.ps1
pwsh -NoProfile -File quality/prepare-sonar.ps1 -InputRoot ./unit-coverage -OutputRoot .venv/cloud-reports
~~~

Review scanner output for SCM warnings, unresolved paths, classified test files, loaded Python XML and LCOV and unexpected omissions. Check file-level line hits in Cloud against the original artifact. Do not exclude production files missing instrumentation. SQL and other language support must be verified from actual indexing. Keep the approved HTML outside source roots.

The [official scan action](https://docs.sonarsource.com/sonarqube-cloud/analyzing-source-code/ci-based-analysis/github-actions-for-sonarcloud) waits up to 300 seconds for the configured gate. The job limit is 15 minutes. A processing error, gate failure or timeout fails the job. The final reminder runs even on failure. GitHub job success alone does not enforce the independent acceptance checklist.

Record the configured gate name, thresholds, measured values and ignored conditions for the exact analysis. Check zero new issues, zero unresolved new vulnerabilities, all relevant security hotspots reviewed, at least 80% new-code coverage and at most 3% new-code duplication. Inspect both main overall and PR new-code results. Missing measures, small-change exemptions or unreviewed findings keep acceptance pending. Classify findings by severity and path, fix justified issues and rerun on the new SHA. Do not automatically make a conditional job a required merge check without reviewing skipped events.
