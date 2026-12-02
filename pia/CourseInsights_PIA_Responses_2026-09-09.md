# CourseInsights
## Privacy and Security Assessment Responses

**Prepared:** 9 September 2026  

**Business owner:** Neha Shivhare (signature/role confirmation pending)  

**Interim developer:** Chhavi Nayyar, Work Learn  

**Production URL:** https://cpp.fly.dev  

**Production hosting:** Fly.io Machine in Toronto, Canada (`yyz`)  

**Document status:** Draft for UBC business owner, Privacy Matters, Faculty ISO, and Cybersecurity review

This document describes CourseInsights as deployed on 9 September 2026. Railway has been disabled and is no longer used to process CourseInsights data. Statements marked **Implemented** describe controls present in the application or verified deployment. Statements marked **Open action** require a UBC decision, signature, vendor document, or administrative handover.

---

# Executive summary

CourseInsights is a shared-password-gated Flask application intended for authorized UBC staff. It converts Qualtrics course-evaluation CSV exports into instructor- and section-level PDF reports. It has no database, object storage, analytics, external AI/LLM integration, email provider, or application performance monitoring service. Analysis is performed locally inside the application Machine using pandas and ReportLab.

The production workload runs on one Fly.io Machine configured in Toronto (`yyz`) with 1 GB memory. The Machine is kept running so a background retention janitor can enforce the one-hour deletion limit even when no requests arrive. Its ephemeral filesystem holds an uploaded CSV only during processing and generated PDFs only until download, discard, the one-hour cleanup sweep, or Machine replacement/restart. Railway has been disabled.

Qualtrics exports and generated reports should be treated as **High Risk personal information** under UBC Information Security Standard U1. The proposed service classification is **Medium Risk Electronic Service**, subject to confirmation by the Faculty ISO and UBC Cybersecurity.

The main residual risks are historical survey/report objects still retained by GitHub's read-only pull-request refs/cache after all branch histories were rewritten, the shared application password instead of individual CWL authentication, possible re-identification in verbatim comments, provider/operator access during the brief processing window, downloaded-report copies outside the application, and Fly.io platform logs/control-plane metadata whose storage location is not established by the Toronto Machine placement alone.

---

# Solution ownership and governance

## 1. Who is responsible for ongoing operation, maintenance, and security?

CourseInsights was built by Chhavi Nayyar as a Work Learn developer. Neha Shivhare is the named proposed business owner. Faculty or Departmental IT, or another designated UBC employee, must be named as technical operator.

| Responsibility | Named person or role | Status |
|---|---|---|
| Business owner: access approvals, PIA, password rotation | Neha Shivhare | Name recorded; role and signature pending |
| Technical operator: Fly.io, GitHub, patching, outages | Faculty/Departmental IT or designated UBC employee | Open action |
| Privacy/security liaison | Faculty ISO / Privacy Matters contact | Open action |
| Interim developer and handover support | Chhavi Nayyar, Work Learn | Temporary |

**Open action:** sign the service-ownership agreement in Appendix A, complete the GitHub and Fly.io handover, enable MFA for all privileged accounts, and rotate `APP_PASSWORD` and `SECRET_KEY` after transfer.

Until ownership and institutional review are complete, CourseInsights should be treated as a limited-use pilot rather than an approved UBC production service.

## 2. Is the application intended for ongoing operational use, and what support is in place?

Yes. The intended use is term-based processing when Qualtrics course-evaluation exports become available.

**Implemented support controls:**

- Direct production dependencies are declared in `requirements.in`; `requirements.txt` locks the production transitive graph with package hashes. A separate `requirements-ci.txt` hash-locks test, audit, and PIA-rendering tools. Docker/CI installs enforce the applicable hashes.
- The Python base image is pinned to an immutable digest. Dependabot is configured for monthly Python, Docker, and GitHub Actions updates.
- GitHub Actions runs automated security/privacy tests, `pip-audit`, Bandit static analysis, PIA rendering, a production image build, SPDX SBOM generation, and Trivy high/critical image scanning on pushes, pull requests, and weekly.
- Local verification on 9 September 2026 passed all tests, `pip-audit`, and Bandit. GitHub security run `34397942681` passed the tests, audit, Bandit scan, image build, SBOM generation, and Trivy image scan.
- Production uses Gunicorn with one worker, warning-level logs, captured output, and a 300-second request timeout.
- Fly.io health-checks `GET /health`; one Toronto Machine remains running to enforce retention cleanup.

| Cadence | Required activity |
|---|---|
| Before each survey-processing period | Confirm the Fly deployment and health check; review authorized users; rotate `APP_PASSWORD` |
| Monthly | Review and merge Dependabot updates; resolve failed security checks; review Fly and GitHub access |
| Staff departure or role change | Revoke administrative access and rotate the shared password immediately |
| Annually | Re-review the PIA, vendor terms, subprocessors, SOC 2 status, and data flows |
| Outage | Technical operator checks Fly Machine status/logs and informs the business owner |

There is no formal SLA. The proposed internal target is next-business-day response during active term-processing periods.

## 3. Approximately how many records are processed annually?

One Qualtrics CSV is processed per run and a batch of PDF reports is generated.

| Measure | Current estimate |
|---|---|
| Survey files per year | 2–4 |
| Survey responses per year | 1,000–5,000 |
| Maximum accepted upload | 20 MB / 10,000 rows / 250 columns |
| Long-term application datastore | None |

**Open action:** Neha Shivhare or the program manager must confirm or correct these figures in writing.

---

# Administration and access control

## 4. Has CWL integration been considered?

Yes. CWL/Shibboleth/OIDC is not currently implemented because institutional sponsorship, application registration, and IST involvement are required.

The interim control consists of:

- a shared application password stored as the Fly.io secret `APP_PASSWORD`;
- a required CWL username or staff identifier typed at login; and
- application audit events containing the typed operator identifier.

The typed identifier is not independently verified and therefore does not provide the identity assurance of CWL SSO.

**Open action:** the business owner should request CWL SAML/OIDC integration through UBC IST for ongoing production use.

## 5. How is the shared password managed, distributed, rotated, and revoked?

**Implemented:** `APP_PASSWORD` is deployed as a Fly.io secret. It is not stored in source code, the Docker image, `fly.toml`, or GitHub.

**Required operating procedure:**

1. The business owner approves access.
2. The password is delivered through a UBC-approved secure channel, not ordinary email or Slack.
3. The owner maintains a named list of authorized CWL identifiers in the Fly.io secret `AUTHORIZED_OPERATORS`. Login is rejected unless the typed identifier is on that list.
4. The password is rotated at least once each academic term and immediately after a holder leaves or changes role.
5. After GitHub/Fly handover, both application secrets are rotated.

Login POSTs are rate-limited to five attempts per 15 minutes using Fly's `Fly-Client-IP` header, validated as an IP address, with the direct remote address as fallback. This slows repeated guessing but is not a substitute for CWL or MFA.

Each authenticated session contains a keyed credential-version value. Changing `APP_PASSWORD` and restarting/redeploying the Fly Machine changes that value and invalidates sessions created under the old password; sessions also have a fixed two-hour expiry.

**Open action:** confirm the exact password holders and approve the rotation procedure.

## 6. Is there a mechanism to log which individual generated a report?

The application records a required, user-entered operator identifier for security-relevant events:

- `login` and `login_failed`;
- `upload` and `upload_failed`;
- `reports_generated`;
- `download` and `download_all`;
- `discard`; and
- `logout`.

Audit events can also contain a random session UUID, analysis type, and report count. They exclude uploaded filenames, PDF filenames, survey rows, comments, and report content. Download URLs use random report UUIDs rather than semantic filenames; the friendly report name appears only in the authenticated result page and `Content-Disposition` response header. Session UUIDs correlate generation and download activity.

Because the operator identifier is typed by a user who authenticates with a shared password, it is an accountability aid and not cryptographic proof of identity. Full individual accountability requires CWL SSO.

---

# Personal information handling

## 7. What personal information is in the Qualtrics export and generated PDFs?

Qualtrics exports may contain:

- course number, course code, section, and term;
- instructor or facilitator names;
- rating-scale responses;
- student demographic responses;
- free-text student comments;
- testimonial-consent flags; and
- names, email addresses, or telephone numbers if collected by the survey.

Generated PDFs may contain:

- aggregated instructor- and section-level results;
- demographic breakdowns only when the response count and every non-zero cell are at least five;
- locally generated rule-based executive summaries; and
- redacted verbatim comments when the applicable response count is at least five.

Unneeded Qualtrics identifiers—including response ID, recipient name/email, IP address, external reference, and precise location metadata—are blanked in memory before report generation. Survey contact fields are redacted and used only to derive a count of respondents who supplied contact information; addresses are not written to PDFs. No survey data is sent to an external AI or other application API.

## 8. Does the application process free-text comments, and is re-identification considered?

Yes. Comments are processed and can be reproduced in reports.

**Implemented controls:**

1. Free-text blocks require at least five non-empty responses. Demographic distributions are withheld in full when their response count or any non-zero cell is below five, preventing exact small-cell disclosure and complementary inference. Aggregated rating-scale results may still be reported under the program's stated policy.
2. Email addresses, telephone-number patterns, IPv4 addresses, and eight-digit identifiers in comments are replaced with redaction placeholders.
3. Reports are intended only for relevant instructors and authorized program staff.

Residual re-identification risk remains above the threshold because writing style, names, or unique events may identify a student even after pattern-based redaction.

**Open action:** the program and Privacy Matters must confirm the threshold of five and explicitly accept or change the use of redacted verbatim comments.

## 9. What do generated reports contain?

Reports contain aggregated quantitative results, instructor- or section-specific analysis, and—only where the relevant free-text and demographic thresholds are met—redacted verbatim comments and demographics. They are not program-wide aggregate reports. Executive summaries are generated locally through deterministic/rule-based logic, not an LLM.

The rule-based summaries use labels such as strengths, areas for improvement, and positive-rating percentages. They are intended to support human program review, not make an autonomous decision about an instructor, employment, discipline, or compensation.

**Open action:** the business owner must confirm the permitted uses, required human review, correction/challenge process, and whether the summary language has been statistically validated. Until then, reports must not be used as the sole basis for an employment or performance-management decision.

---

# Retention and deletion

## 10. What evidence validates that files and reports are deleted?

| Data | Implemented deletion behavior |
|---|---|
| Uploaded CSV | Saved under a random UUID filename and deleted in a `finally` block immediately after processing succeeds or fails |
| Individually downloaded PDF | The server copy is unlinked using Flask's `after_this_request` after the response is prepared; an interrupted client transfer may require regeneration |
| Download-all ZIP source PDFs | The complete server-side result directory is deleted using `after_this_request` after the ZIP response is prepared |
| Discarded results | Deleted when the user selects “Analyze another file” |
| Orphaned files | Removed after `MAX_FILE_AGE_SECONDS`, currently one hour, by request-time and every-minute production sweeps |
| Machine filesystem | Ephemeral; any remainder is lost when the Fly Machine is replaced/recreated |

The one-hour rule is enforced both on requests and by a production background janitor that checks every minute. The Fly configuration keeps one Toronto Machine running so cleanup does not pause while the service is idle.

There is no database, Fly Volume, object-storage bucket, or application backup. Automated tests verify upload deletion, download deletion, stale-result deletion, and session-bound download authorization. Download deletion is implemented in the `/download`, `/download-all`, and `/discard` routes.

Application deletion does not delete the source export in Qualtrics or on the uploader's device, and it does not delete a downloaded PDF/ZIP from the staff member's browser download folder, endpoint backup, email, or file-sharing service. Those copies are outside CourseInsights and require an approved records-retention/distribution procedure.

**Open action:** the business owner must define the approved report repository, recipients, retention period, secure distribution method, backup treatment, and destruction responsibility. Staff should not leave reports indefinitely in Downloads or distribute them through unapproved email/file-sharing channels.

## 11. Could personal information appear in logs, monitoring, temporary files, backups, or crash reports?

Application logs are designed not to contain uploaded filenames, PDF filenames, survey rows, comments, or exception messages. Download paths contain only random session/report UUIDs. Unhandled failures log only the exception type. Analyzer standard output, which can include instructor names, is redirected to an in-memory buffer and discarded during web processing. Production traceback output is suppressed. Unneeded Qualtrics response IDs, recipient names/emails, IP addresses, external references, and location metadata are blanked in memory after any required response filtering/deduplication and before report analysis.

Fly.io receives application stdout/stderr, including the application audit events and Gunicorn request logs. Fly's current public documentation says searchable application logs are retained for seven days. The geographic storage/processing location of this log service has not been confirmed. Fly's public subprocessor list includes providers outside Canada and identifies some AI-assisted log analysis and incident-summary activities. Survey payloads are not intentionally written to the logs, which limits—but does not eliminate—the risk.

Temporary files exist only in `/tmp/ci_uploads` and `/tmp/ci_results` during an active session. The application uses no analytics, APM, Sentry integration, application database, persistent volume, or backup service.

Authenticated result pages and `Content-Disposition` headers contain friendly instructor/course report names. These can appear in the authorized user's screen, browser download history, downloaded filenames, endpoint telemetry, or endpoint backups even though they are excluded from Fly request paths.

**Open action:** obtain written confirmation from Fly.io about log location, support access, whether CourseInsights logs can enter AI-assisted support/incident tooling, applicable opt-outs, and the contractual retention commitment.

## 12. What happens if processing fails, the server crashes, or the user leaves?

- On processing failure, the CSV is deleted by the `finally` block and the user receives a generic error.
- If the Machine fails, Fly may restart or replace it; the application has no persistent data volume.
- If the user leaves, processing may finish, but the CSV is still deleted. Remaining PDFs are deleted by download, discard, the one-hour sweep, or Machine replacement.
- The Fly configuration keeps one Machine running so the periodic retention janitor continues while the application is idle.

## 13. Was a development or staging environment used, and does it hold real data?

Development has been performed locally on the developer's workstation. Production consists of the Fly.io application `cpp`; there is no separate staging environment. Railway has been disabled.

The repository includes synthetic sample-report generators. The current `.gitignore` and `.dockerignore` exclude CSV, PDF, and `data/` content.

**Historical-data finding (identified 9 September 2026):** earlier Git commits contained deleted Qualtrics CSVs and generated instructor reports. On 9 September, all four branch histories were rewritten and atomically force-pushed; branch verification found no affected path. GitHub's immutable `refs/pull/*` for older closed/merged pull requests still retain the old commits, however, and the old commit API remains accessible. GitHub Support purge and old-clone replacement remain required before eradication is complete.

Project-tree copies of Qualtrics exports and a derived summary were removed on 7 September 2026.

On 9 September 2026, exact-name searches found no affected survey CSV or generated instructor-report filenames in the current project, Downloads, Desktop, Documents, Trash, or user CloudStorage directories. Unmounted Time Machine/endpoint backups and unknown external clones cannot be verified from the application repository.

Downloaded reports are expected to exist on authorized staff devices or an approved UBC repository for the retention period selected by the business owner; they are not development/staging data. The owner must distinguish these authorized records from uncontrolled copies.

**Open action:** notify Neha Shivhare and the appropriate UBC privacy/security contact; preserve a minimal incident record; identify repository collaborators, clones, forks, and backups; rewrite all branches/tags to remove the affected blobs after approval; coordinate GitHub cache cleanup; rotate/replace affected clones; verify the objects are unreachable; and document the result. Also confirm that no uncontrolled copies remain in developer Trash, Downloads, desktop folders, Time Machine, personal cloud storage, old clones, or forks after handover, and document the approved location/lifecycle for staff-downloaded reports.

---

# Hosting and architecture

## 14. Alignment with UBC Information Security Standards

| Theme | Current control |
|---|---|
| Transmission | HTTPS through Fly Proxy with HSTS |
| Authentication | Shared secret, constant-time comparison, fail-closed configuration, required operator identifier, login rate limiting, two-hour fixed session |
| Session security | `__Host-` prefixed Secure, HttpOnly, SameSite cookie; session clearing at login; CSRF tokens for state-changing forms |
| Authorization | Authentication required for upload/download; analysis-type allow-list |
| Input validation | UTF-8 CSV content validation, binary-signature rejection, 20 MB/10,000-row/250-column limits, 100-report/75 MB output limits, UUIDv4 session IDs, safe generated filenames, path-containment checks |
| Logging | Content-minimized audit events; analyzer-output and traceback suppression |
| Retention | No persistent application store; delete after processing/download; request-time and periodic one-hour orphan sweep |
| Third-party application services | No CDN, analytics, AI/LLM, email, or APM integration; assets self-hosted |
| Secrets | `APP_PASSWORD` and `SECRET_KEY` stored as Fly.io secrets; production fails closed if absent |
| Runtime isolation | Container runs as an unprivileged user; application-created files use owner-only permissions |

Proposed U1 classification: **High Risk personal information**. Proposed service classification: **Medium Risk Electronic Service**.

**Open action:** Faculty ISO and UBC Cybersecurity must review and accept or revise the classification and mapping in Appendix B.

## 15. Architecture and data flow

```text
UBC staff browser
        |
        | HTTPS / TLS + HSTS
        v
Fly.io public ingress / Fly Proxy
        |
        v
Fly Machine: cpp, Toronto (yyz), ephemeral filesystem
        |
        +--> Gunicorn (1 worker) --> Flask session/authentication
        |
        +--> /tmp/ci_uploads/<uuid>.csv
        |          |
        |          v
        |     Local pandas + ReportLab analysis
        |          |
        |          +--> CSV deleted immediately in finally block
        |
        +--> /tmp/ci_results/<session-uuid>/*.pdf
                   |
                   +--> HTTPS download to authorized staff
                   +--> deletion after download/discard
                   +--> request-time + periodic one-hour sweep
```

The Fly public ingress layer is global, but the application Machine and its ephemeral workload filesystem are configured in Toronto (`yyz`). No application payload is intentionally sent to another API. The Fly control plane, searchable logs, account services, support tooling, and subprocessors are separate provider services and should not be described as Canadian-resident without vendor confirmation.

## 16. Hosting region, Canadian residency, and SOC 2

**Verified deployment facts on 9 September 2026:**

- Fly application name: `cpp`
- Public URL: https://cpp.fly.dev
- Application Machine region: Toronto, Canada (`yyz`)
- Machine count/configuration: one shared-CPU Machine with 1 GB memory
- Machine behavior: one Machine kept running for periodic retention enforcement
- Public ingress: shared IPv4 and dedicated IPv6
- Secrets: `APP_PASSWORD` and `SECRET_KEY` deployed
- Persistent Fly Volumes: none configured
- Railway: disabled

Fly.io publicly states that it is SOC 2 Type 2 certified and that its hardware runs in ISO 27001 datacentres. The SOC 2 report itself has not been attached to this PIA. Fly publishes a subprocessor list and a GDPR-oriented DPA/compliance process.

Toronto placement supports Canadian residency for the application Machine and its ephemeral processing filesystem. It does not, by itself, establish Canadian residency for Fly account data, image builds, global ingress metadata, logs, support operations, or subprocessors.

**Open action:** Neha Shivhare or the technical operator must obtain/execute the applicable Fly agreement, request the SOC 2 Type 2 report, archive the current subprocessor list, and obtain written clarification about logs, support access, build infrastructure, and any provider processing outside Canada. Privacy Matters must decide whether those residual foreign platform flows are acceptable.

## 17. Can Fly.io staff or subcontractors access application data?

Fly.io and its datacentre operators have the technical capability to operate the infrastructure that processes the application. There is no application-level encryption preventing provider access while CSV data is actively being processed. Fly's public terms contain confidentiality obligations, and the short data lifetime and absence of a persistent dataset reduce exposure.

Fly's public subprocessor list includes hosting, observability, support, security, billing, and AI-assisted operational providers in several countries.

**Open action:** obtain contractual and technical confirmation covering privileged support access, access logging/approval, incident response, subprocessors, and any circumstances in which application logs or live Machine data may be accessed.

## 18. What third-party services are used?

The application itself does not call analytics, telemetry, AI/LLM, email, monitoring, or other external APIs. Front-end assets are self-hosted and the Content Security Policy restricts loading to the application origin.

The sole production runtime provider is Fly.io and its disclosed subprocessors. GitHub hosts source code and CI metadata and is not part of the intended live survey-processing flow. Historical survey/report artifacts have been removed from all branch histories, but GitHub must remain in the incident/remediation and data-flow record until Support removes the affected read-only pull refs/cached objects and the purge is independently verified. Railway is disabled.

---

# Security controls and incident response

## 19. Has CourseInsights undergone security review?

No independent penetration test or formal UBC Cybersecurity review has been completed.

Code-level work completed during September 2026 covers authentication, CSRF protection, fixed session settings, session-bound result authorization, opaque report URLs, strict security headers, logging minimization, periodic retention enforcement, Fly-aware rate limiting, structured upload limits, safe generated filenames, PDF-markup neutralization, question/cell-level small-number suppression, identifier redaction, download deletion, a non-root container, a digest-pinned base image, hash-locked dependencies, Dependabot, `pip-audit`, Bandit static analysis, SBOM generation, and Trivy container scanning.

The repository's previous CodeQL job could not publish results because GitHub code scanning is not enabled for this private repository. It has been replaced with Bandit, which provides static security analysis without requiring GitHub Advanced Security. Local execution of the updated test/audit/static-analysis pipeline passes.

**Open action:** request UBC Cybersecurity review before production approval.

## 20. What technical security and secret-management controls are in place?

**Implemented:**

- HTTPS and HSTS;
- strict Content Security Policy, `X-Frame-Options: DENY`, `X-Content-Type-Options`, cross-origin isolation policies, `Referrer-Policy`, `Cache-Control: no-store`, and `Permissions-Policy`;
- shared-password authentication with constant-time comparison and fail-closed behavior;
- required operator identifier;
- fixed two-hour session lifetime with a `__Host-` prefixed Secure, HttpOnly, and SameSite cookie;
- CSRF tokens on login, upload, logout, and discard;
- Fly-client-IP-aware login rate limiting;
- UTF-8 CSV validation, binary-signature rejection, 20 MB/10,000-row/250-column input limits, and 100-report/75 MB output limits;
- analysis-type allow-list;
- UUID session identifiers, session-bound result authorization, safe generated filenames, and path-containment validation;
- ReportLab markup neutralization for survey-provided text;
- production Gunicorn with debug disabled and traceback minimization;
- non-root container execution and owner-only application file permissions;
- Fly.io secrets for `APP_PASSWORD` and `SECRET_KEY`; and
- no external application API credentials.

**Not implemented:** CWL SSO, per-user application authorization, MFA within the application, a dedicated WAF, application-level encryption of `/tmp`, and durable security-event export.

## 21. How are source control, privileged access, and incident records managed?

Source code is in the private GitHub repository `chhaviiiii/CPP`. All branch histories were rewritten to remove historical survey/report artifacts; GitHub pull-ref/cache purge remains pending. The current repository and Fly application are still under developer-controlled accounts pending institutional handover. Dependabot and the security workflow are enabled. `main` now requires the two security jobs, an up-to-date linear-history pull request, one approval, resolved conversations, and disallows force pushes/deletion. Administrator enforcement remains off while there is only one repository owner to avoid an unrecoverable review lockout.

Available records include:

- GitHub commit, pull-request, workflow, and Dependabot history;
- Fly deployment and Machine history;
- seven days of searchable Fly application logs according to current public documentation; and
- application audit events containing operator identifier, action, and session UUID.

**Open action:** obtain GitHub Support purge confirmation and complete access/clone review; transfer GitHub and Fly.io administration to UBC-managed accounts; require MFA; add a UBC co-owner and then enforce branch protection for administrators; minimize memberships; rotate secrets after transfer; and name an incident contact.

---

# Implemented changes and current status

| Item | Status as of 9 September 2026 |
|---|---|
| Operator identifier and minimized audit events | Implemented |
| Login rate limit | Implemented |
| Delete CSV after processing | Implemented |
| Delete PDFs after download/discard and one-hour sweep | Implemented |
| Small-number suppression below five | Implemented |
| Unneeded Qualtrics identifier removal; email, phone, IP, and eight-digit ID redaction | Implemented |
| Analyzer-output and traceback minimization | Implemented |
| Pinned dependencies and Dependabot | Implemented |
| Automated security/privacy tests | 15 tests passing locally and in GitHub run `34397942681` |
| `pip-audit` | Configured; local audit found no known vulnerabilities |
| Bandit static analysis | Configured; local medium/high-severity scan passed |
| Hash-locked transitive dependencies | Implemented and clean-environment installation verified |
| Digest-pinned base image, SPDX SBOM, Trivy image scan | Implemented; GitHub run `34397942681` passed |
| CodeQL | Replaced because GitHub code scanning is unavailable on the current private-repository plan |
| CSRF, result-session authorization, strict CSP | Implemented |
| Non-root container and private file permissions | Implemented |
| Periodic one-hour retention enforcement | Implemented and deployed to Fly |
| Production `SECRET_KEY` requirement | Implemented |
| Fly.io Toronto deployment | Implemented and verified |
| Railway processing | Disabled |
| Historical survey/report blobs in Git | Removed from all branches; GitHub read-only pull-ref/cache purge and clone review pending |
| CWL SSO | Not implemented |
| UBC ownership and provider handover | Open |
| Vendor due diligence and UBC approvals | Open |

---

# Appendix A — close-out action register and sign-off

## A1. Service ownership agreement

**Service:** CourseInsights, CPP course-evaluation report generator  
**Business owner:** Neha Shivhare  
**Business-owner role:** ____________________________________  
**Technical operator:** ____________________________________  
**Privacy/security liaison:** ____________________________________  
**Interim developer:** Chhavi Nayyar, Work Learn  
**Handover date:** ____________________________________

The business owner accepts accountability for access approvals, the authorized-user list, term-based password rotation, annual PIA review, and decisions about who may upload Qualtrics exports.

The technical operator accepts accountability for GitHub and Fly.io administration, dependency/security maintenance, incident and outage response, and management of `APP_PASSWORD` and `SECRET_KEY`.

**Business-owner signature:** ____________________  **Date:** __________  
**Technical-operator signature:** ____________________  **Date:** __________

## A2. GitHub and Fly.io handover

- [ ] Notify the business owner and UBC privacy/security contact about the historical survey/report blobs and completed branch rewrite.
- [x] Identify affected paths/commits, current repository access, forks, branches, and pull refs without unnecessarily copying the personal information.
- [x] Rewrite and force-push all branch histories after explicit repository-owner authorization.
- [ ] Ask GitHub Support to remove the affected read-only pull refs/cached objects and verify a fresh mirror.
- [ ] Require collaborators to delete or replace old clones; verify affected Git objects are no longer reachable.
- [ ] Create or identify UBC-managed GitHub and Fly.io accounts/organization.
- [ ] Add the UBC technical operator and confirm access.
- [ ] Require MFA for every privileged account.
- [ ] Transfer or institutionalize ownership of the private GitHub repository.
- [x] Protect `main`: required security checks, linear-history pull request, one approval, resolved conversations, no force pushes/deletion.
- [ ] After adding a UBC co-owner, enforce the protection rules for administrators.
- [ ] Transfer or institutionalize administration of Fly application `cpp`.
- [ ] Confirm no application secrets are stored in GitHub or `fly.toml`.
- [ ] Rotate `APP_PASSWORD` and `SECRET_KEY` after transfer.
- [ ] Remove or downgrade the Work Learn developer's access at the agreed handover date.

## A3. Program confirmations

1. Estimated volume of 2–4 CSV files and 1,000–5,000 responses per year is:  
   [ ] Confirmed  [ ] Corrected to: ____________________________________

2. Authorized shared-password holders:

| CWL | Name | Role |
|---|---|---|
| | | |
| | | |
| | | |

3. Password rotation each academic term and immediately after departure/role change:  
   [ ] Approved  [ ] Changes required: ____________________________________

4. Privacy rule:

> We accept that each free-text block requires at least five non-empty responses and that an entire demographic distribution is withheld when its total response count or any non-zero cell is below five. Rating-scale aggregates remain available under the program policy. Eligible comments may be reproduced verbatim after pattern-based redaction of email addresses, telephone numbers, IPv4 addresses, and eight-digit identifiers. We acknowledge residual re-identification risk and will distribute reports only to relevant instructors and authorized program staff.

   [ ] Approved by program  [ ] Approved by Privacy Matters  [ ] Changes required

5. Local-data confirmation:

> No Qualtrics course-evaluation export or generated report remains on the developer workstation, Trash, personal cloud storage, or personal backup after handover.

   **Confirmed by:** ____________________  **Date:** __________

## A4. Fly.io vendor due diligence

- [ ] Execute or obtain the applicable Fly.io Data Processing Agreement.
- [ ] Obtain and attach the current SOC 2 Type 2 report.
- [ ] Archive the current Fly.io subprocessor list.
- [ ] Confirm application-log and control-plane data locations.
- [ ] Confirm the seven-day searchable-log retention commitment.
- [ ] Confirm privileged support-access controls and audit records.
- [ ] Clarify whether CourseInsights logs can be processed by AI-assisted support or incident-summary subprocessors and whether this can be disabled.
- [ ] Confirm the scope of Canadian processing for `yyz` Machines, ephemeral root filesystems, builds, logs, and backups.
- [ ] Record Privacy Matters' acceptance or required treatment of residual foreign platform processing.

Suggested request:

> UBC Continuing and Professional Programs is completing a Privacy Impact Assessment for CourseInsights, a shared-password-gated application intended for authorized staff and running on one Fly Machine in Toronto (`yyz`). It briefly processes High Risk course-evaluation data in an ephemeral filesystem and has no database or persistent volume. Please provide the current SOC 2 Type 2 report, applicable DPA, current subprocessors, searchable-log retention and storage locations, privileged-support-access controls, and confirmation of which workload, log, build, backup, support, and control-plane data remain in Canada. Please also clarify whether application logs may be used by AI-assisted log-analysis or incident-summary tools and whether those uses can be disabled.

## A5. UBC reviews

- [ ] Faculty ISO confirms U1 and electronic-service classification.
- [ ] Privacy Matters reviews and approves the PIA and residual-risk treatment.
- [ ] UBC Cybersecurity completes an application review.
- [ ] The business owner decides and sponsors CWL SSO.
- [ ] The unit records CourseInsights in the applicable service/information inventory.
- [ ] An incident contact and escalation procedure are documented.

---

# Appendix B — UBC Information Security Standards mapping

| Standard | Current treatment | Remaining gap/action |
|---|---|---|
| U1 Classification | Treat CSVs and reports as High Risk PI; proposed Medium Risk service | Faculty ISO acceptance and unit inventory |
| U2 Passwords | Fly secret, constant-time comparison, Fly-aware rate limiting, term rotation procedure | Shared credential; implement CWL SSO |
| U3 Transmission | HTTPS and HSTS | Staff procedure must prohibit ordinary-email transfer of exports |
| U4 Incidents | Audit events and seven-day searchable Fly logs | Name incident contact; document preservation/escalation |
| U5 Encryption | TLS in transit; no persistent datastore; Fly secrets | No application-level `/tmp` encryption; obtain provider assurances |
| U6 Remote work | HTTPS access; follow unit VPN/remote-work policy | Procedural confirmation |
| U7 Devices | No intended local retention | Confirm FileVault and removal of local/cloud copies |
| U8 Destruction | CSV deletion, PDF deletion, request-time and periodic one-hour sweeps, ephemeral Machine | Review test evidence after material changes |
| U9 Service providers | Fly.io only for production infrastructure | DPA, SOC 2, subprocessors, logs, support-access review |
| U12 Restricted software | No known restricted-software classification | Complete PIA and institutional review |

UBC Policy SC14 is the parent policy. Course-evaluation data containing comments and instructor-identifiable results is personal information under FIPPA.

---

# Appendix C — request templates

## C1. UBC Cybersecurity review

**Subject:** CourseInsights (CPP) — application security review request

> CourseInsights is a shared-password-gated Flask application intended for authorized staff that converts Qualtrics course-evaluation CSVs into PDF reports. Production runs on one Fly.io Machine in Toronto (`yyz`) with no database, object storage, or persistent volume. Controls include authentication, CSRF protection, fixed secure sessions, session-bound downloads, minimized logs, periodic retention enforcement, strict security headers, rate limiting, structured upload limits, small-number suppression, identifier redaction, safe PDF rendering, non-root execution, pinned dependencies, automated tests, `pip-audit`, and Bandit static analysis. Please review the application and attached PIA before institutional production approval.

## C2. CWL SSO request

**Subject:** Request for CWL SAML/OIDC integration — CourseInsights

> CourseInsights currently uses a shared password plus a required typed CWL/staff identifier as an interim control. We request CWL SSO so authentication is individual and access follows the employee lifecycle. Business owner: Neha Shivhare. Application URL: https://cpp.fly.dev. Intended users: authorized CPP program staff, currently estimated at two to five.

## C3. PIA package contents

Attach:

- this completed and signed document;
- completed PIA03746 self-assessment answer sheet;
- completed Git-history incident/remediation record;
- GitHub Support sensitive-data purge request and closure confirmation;
- signed CourseInsights report-handling procedure;
- technical evidence record dated 9 September 2026;
- Fly.io DPA and SOC 2 Type 2 report;
- archived Fly.io subprocessor list and provider responses;
- Faculty ISO classification decision;
- UBC Cybersecurity review outcome;
- named password-holder and volume confirmations; and
- evidence of GitHub/Fly.io handover and secret rotation.

---

# Appendix D — field-level information inventory

| Information category | Source and purpose | Report/log disclosure | Application retention and remaining action |
|---|---|---|---|
| Qualtrics response ID | Export metadata; used only for response filtering/deduplication | Not included in reports or intended logs | Blanked in memory before analysis; CSV deleted after processing |
| Recipient name/email, IP address, external reference, precise location | Qualtrics metadata; not required for reporting | Not included in reports or intended logs | Blanked in memory before analysis; historical Git copies require incident remediation |
| Course code/number/title, section, term/start date | Qualtrics/program metadata; groups and labels reports | Included in relevant PDFs; friendly names shown to authenticated user and downloaded filename | Server copy follows one-hour/download deletion; downloaded-record lifecycle must be approved |
| Instructor/facilitator name | Qualtrics/program metadata; identifies report subject | Included in relevant PDFs and friendly downloaded filename; excluded from request URL after opaque-ID change | Same as generated reports; restrict distribution |
| Rating-scale/usefulness responses | Student survey; aggregate course/instructor evaluation | Aggregated counts/percentages and rule-based summaries | Raw CSV deleted after processing; report lifecycle applies |
| Free-text comments | Student survey; qualitative program improvement | Verbatim only when at least five non-empty responses, after limited pattern redaction | Raw text deleted with CSV/server PDF; downloaded-report lifecycle and residual re-identification approval required |
| Employment, education, funding, affiliation, job title and other demographics | Student survey; program analysis | Distribution withheld in full if total or any non-zero cell is below five; sparse text withheld | Raw CSV deleted after processing; business owner must confirm necessity for each field |
| Contact response | Student survey; count of respondents willing to provide contact | Contact value excluded; report may show only a provided/not-provided aggregate count subject to disclosure rules | Direct value redacted in memory and deleted with CSV |
| Testimonial choice | Student survey; program follow-up planning | Aggregate only when demographic disclosure controls permit | Raw CSV deleted; report lifecycle applies |
| Typed CWL/staff identifier | Login form; interim accountability | Stored in signed, non-encrypted session cookie and application audit event | Fixed two-hour cookie; Fly searchable log retention currently seven days |
| Session/report UUIDs | Application-generated; authorization and event correlation | Request path and audit events; no semantic filename in URL | Results expire within one hour; searchable log retention currently seven days |
| Source CSV on Qualtrics/uploader device | Qualtrics and staff endpoint; source record | Outside CourseInsights | Program records schedule and secure transfer/destruction procedure required |
| Downloaded PDF/ZIP | CourseInsights output on staff endpoint/approved repository | Contains High Risk PI described above | Outside CourseInsights; approved recipients, repository, retention, backups, and destruction required |

**Open action:** the business owner and Privacy Matters must confirm the purpose, necessity, legal authority, collection notice, and retention schedule for each source field. Remove any export columns that are not necessary before upload where Qualtrics export configuration permits.

---

# Public references reviewed

- Fly.io application logs: https://fly.io/docs/monitoring/search-logs/
- Fly.io logging architecture: https://fly.io/docs/monitoring/logging-overview/
- Fly.io security: https://fly.io/security/
- Fly.io compliance: https://fly.io/compliance/
- Fly.io subprocessors: https://fly.io/legal/sub-processors/
- Fly.io privacy statement: https://fly.io/legal/privacy-policy/
- Fly.io terms: https://fly.io/legal/terms-of-service/

Public provider documentation can change. The business owner or technical operator should archive the versions relied upon when the PIA is approved.
