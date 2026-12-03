# CourseInsights security and incident procedure

## Supported deployment

Only the current `main` branch deployed as Fly.io application `cpp` in Toronto
(`yyz`) is supported. Railway is disabled. Production data must not be processed
by local development copies.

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
2. Preserve the relevant Fly logs, deployment history, GitHub history, and
   application audit events before their retention windows expire. Do not copy
   survey payloads into the incident ticket.
3. Inform the business owner and UBC Cybersecurity. Follow their direction on
   containment and privacy-breach assessment.
4. Revoke affected GitHub/Fly memberships and tokens.
5. Rotate `APP_PASSWORD` and `SECRET_KEY` in Fly.io. Never send their values by
   ordinary email, Slack, GitHub, or an incident ticket.
6. If directed, replace the Fly Machine to destroy any remaining ephemeral
   filesystem contents.
7. Document scope, affected individuals/data, actions, and required notices.

Historical survey/report objects in Git history (documented in the
Git-history incident record kept with the PIA documents) are a current
potential privacy incident. Branch histories were rewritten on 9 September 2026 after repository-
owner authorization. Do not reuse an old clone or merge an old branch. GitHub
Support pull-ref/cache purge and UBC incident/privacy review remain required.

## Routine security operations

- Require MFA for every GitHub and Fly.io administrator.
- Keep the authorized-user list outside the application and review it before
  each survey-processing period.
- Rotate the shared application password each academic term and immediately
  after a holder leaves or changes role.
- Review and merge supported dependency updates monthly.
- Require the security workflow (tests, `pip-audit`, Bandit, SBOM generation,
  and Trivy image scanning) to pass before deployment.
- Review Fly.io's DPA, SOC 2 report, subprocessors, support-access controls, and
  log location/retention annually.
- Re-run the PIA and security review after material changes to authentication,
  hosting, retention, report contents, or integrations.
