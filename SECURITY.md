# CourseInsights security and incident procedure

## Supported deployment

Only the current `main` branch, run with Docker Desktop on the user's own
computer (`Start CourseInsights.command` / `.bat`), is supported. There is no
hosted copy: the former Fly.io and Railway deployments have been shut down.

## Reporting a suspected incident

Do not put survey data, names, comments, credentials, or screenshots containing
personal information in a GitHub issue.

Report suspected compromise, unauthorized disclosure, lost credentials, or
unexpected data retention immediately to:

1. the CourseInsights business owner, Neha Shivhare;
2. the named technical operator; and
3. UBC Cybersecurity/SOC through the approved UBC incident channel.

The business owner must confirm the current UBC reporting address and escalation
path during PIA close-out.

## Initial response

1. Stop new CourseInsights use and record the detection time.
2. Preserve the relevant GitHub history and the container's audit log
   (Docker Desktop → Containers → courseinsights → Logs). Do not copy survey
   payloads into the incident ticket.
3. Inform the business owner and UBC Cybersecurity. Follow their direction on
   containment and privacy-breach assessment.
4. Revoke affected GitHub memberships and tokens.
5. If directed, stop and delete the courseinsights container in Docker Desktop;
   its uploads and reports live only in memory and are erased with it.
6. Document scope, affected individuals/data, actions, and required notices.

Historical survey/report objects in Git history (documented in the
Git-history incident record kept with the PIA documents) are a current
potential privacy incident. Branch histories were rewritten on 9 September 2026 after repository-
owner authorization. Do not reuse an old clone or merge an old branch. GitHub
Support pull-ref/cache purge and UBC incident/privacy review remain required.

## Routine security operations

- Require MFA for every GitHub administrator.
- Review and merge supported dependency updates monthly.
- Require the security workflow (tests, `pip-audit`, Bandit, SBOM generation,
  and Trivy image scanning) to pass before merging to `main`, since users
  always download the latest `main`.
- Re-run the PIA and security review after material changes to authentication,
  hosting, retention, report contents, or integrations.
