# CourseInsights technical evidence

**Collected:** 9 September 2026  
**Production:** `https://cpp.fly.dev`  
**Fly application:** `cpp`

## Local verification

| Check | Result |
|---|---|
| Security/privacy unit tests | 15 passed |
| Clean hash-locked dependency installation | Passed |
| `pip check` | No broken requirements |
| `pip-audit -r requirements.txt` | No known vulnerabilities |
| Bandit application scan | Passed |
| Python bytecode compilation | Passed |
| PIA PDF/DOCX rendering | Passed |
| GitHub workflow/Dependabot YAML parsing | Passed |
| `flyctl config validate` | Passed |

## Production deployment

| Evidence | Result |
|---|---|
| Deployment image | `cpp:deployment-01M23VC3M50047HM5BZ4RANQXZ` |
| Remote image build | Passed; image size 96 MB |
| Machine | `827350c27e3e68`, version 6 |
| Region/state | `yyz`, started |
| Fly HTTP health check | Passing |
| Public `GET /health` | HTTP 200, body `ok` |
| Live login smoke test | CSRF field and password field present; operator example text absent |

The live health response included HSTS, a self-only CSP with inline script/style
disallowed, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
`Referrer-Policy: no-referrer`, `Cache-Control: no-store`, COOP/CORP, and a
restrictive Permissions Policy.

## Supply-chain evidence

- `requirements.in` records direct dependencies.
- `requirements.txt` locks the transitive graph with SHA-256 package hashes.
- `requirements-ci.in` and `requirements-ci.txt` separately lock test, audit,
  and PIA-rendering tools with SHA-256 package hashes.
- The production Python base image is pinned to an immutable OCI digest.
- Dependabot covers Python, Docker, and GitHub Actions.
- The revised GitHub workflow builds the production image, generates an SPDX
  SBOM, and runs Trivy against high/critical fixed vulnerabilities.
- [GitHub security run 34397942681](https://github.com/chhaviiiii/CPP/actions/runs/34397942681)
  passed both the
  test/audit/static-analysis job and container-build/SBOM/Trivy job.

## Privacy-incident evidence

A path-only Git-history inventory found 31 historical sensitive paths (8 CSV,
23 PDF). After explicit repository-owner authorization, all four current branch
histories were rewritten and atomically force-pushed. Local and GitHub branch
checks show no affected path, GitHub reports one collaborator and no forks, and
the approved PIA PDF remains present.

GitHub's read-only pull refs for older pull requests still retain historical
commits. The API rejected ref deletion because `refs/pull/*` is read-only, and a
fresh mirror still receives the affected objects through those refs. GitHub
Support purge and subsequent fresh-mirror verification remain required. See
`Git_History_Incident_Remediation.md`.

`main` branch protection now requires the two security jobs, strict/linear
pull requests, one approval, and resolved conversations, and blocks force
pushes/deletion. Administrator enforcement awaits a second UBC-managed owner.

Exact-name searches found no affected survey CSVs or generated instructor
reports in the current project, Downloads, Desktop, Documents, Trash, or user
CloudStorage directories. Unmounted backups and unknown external clones remain
outside local verification.
