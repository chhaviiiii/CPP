# CourseInsights — Privacy & Security Assessment Responses

Prepared 2026-09-07. Describes the application **as currently implemented** on Railway (`app.py`, `privacy_controls.py`, `survey_analyzer.py`, `comprehensive_course_section_analysis.py`).

Close-out steps that still need a UBC signature or a Railway/GitHub click are in `[pia/Remaining_Actions.md](pia/Remaining_Actions.md)`.


| Marker             | Meaning                                         |
| ------------------ | ----------------------------------------------- |
| **Implemented**    | In the running code                             |
| **Program action** | Needs a named UBC owner, IST, or a confirmation |


---

## Solution Ownership and Governance

### 1. Who is responsible for ongoing operation, maintenance, and security?

The application was built by a Work Learn student developer (Chhavi Nayyar) and is still operated from that developer’s GitHub and Railway accounts.

**Recommended permanent owner (to be confirmed in writing):** the Continuing and Professional Programs (CPP) program manager, with Faculty / Departmental IT as technical backup.

Until that designation is signed, CourseInsights should be treated as a **pilot / limited-use tool**, not a production UBC service.

**Program action:** complete the one-page service-ownership agreement in `pia/Remaining_Actions.md`.


| Responsibility                                            | Named role                                    |
| --------------------------------------------------------- | --------------------------------------------- |
| Business owner (access approvals, PIA, password rotation) | Program manager                               |
| Technical operator (Railway, GitHub, patching, outages)   | Faculty / Departmental IT or designated staff |
| Privacy / security liaison                                | Faculty ISO / Privacy Matters contact         |
| Interim developer (handover only)                         | Work Learn developer, until transfer date     |


**Transfer checklist:** GitHub org ownership, Railway project ownership, rotation of `APP_PASSWORD` and `SECRET_KEY`, MFA on all privileged accounts.

### 2. Is the application intended for ongoing operational use, and what support is in place?

Yes. It is used each term when Qualtrics course-evaluation exports are released.

**Implemented support tooling:**

- Fully pinned Python dependencies in `requirements.txt`
- GitHub Dependabot (monthly pip and Actions updates)
- GitHub Actions workflow (`.github/workflows/security.yml`) running `pip-audit` and CodeQL on every push/PR and weekly
- Production Gunicorn started with `--log-level warning --capture-output` so routine tracebacks are not dumped to logs

**Documented support cadence (owner’s job after handover):**


| Cadence                           | Activity                                                                                    |
| --------------------------------- | ------------------------------------------------------------------------------------------- |
| Each term (before survey release) | Rotate `APP_PASSWORD`; review authorized operator list                                      |
| Monthly                           | Merge Dependabot PRs; run `pip-audit` if CI is red; apply Railway platform updates          |
| After any staff departure         | Immediate password rotation and access revocation                                           |
| Annually                          | Re-review this PIA; confirm Railway DPA / SOC 2 still current                               |
| Outage                            | Technical operator checks Railway status, restarts the service, notifies the business owner |


There is no formal SLA. Recommended internal target: next-business-day response during term-processing windows.

### 3. Approximately how many records are processed annually?

The application processes **one Qualtrics CSV export per run** and generates a batch of PDF reports. Nothing is retained after the run.


| Measure                  | Estimate                     |
| ------------------------ | ---------------------------- |
| Survey files / year      | 2–4                          |
| Survey responses / year  | 1,000–5,000                  |
| Maximum accepted upload  | 50 MB (`MAX_CONTENT_LENGTH`) |
| Typical Qualtrics export | Well under 50 MB             |
| Long-term datastore      | None                         |


**Program action:** confirm these volume figures with the program.

---

## Administration and Access Control

### 4. Has CWL integration been considered?

CWL / Shibboleth / OIDC was not implemented. UBC SSO requires institutional sponsorship, application registration, and IST involvement, which a Work Learn project did not have.

**Interim control now in the application (not a substitute for CWL):**

- Shared application password (`APP_PASSWORD`, Railway environment variable)
- Required **operator identifier** (UBC CWL username or staff ID) at login
- That identifier is stored in the session and written to application audit lines (see Q6)

**Program action:** for production, request CWL integration through UBC IST (SAML/OIDC). Until then, treat the shared password plus named operator field as an interim control and keep the authorized-user list current.

### 5. How is the shared password managed, distributed, rotated, and revoked?

**Storage:** Railway environment variable only. Not in source, images, or logs.

**Provisioning:**

1. Access request approved by the service owner.
2. Password sent via a UBC-approved secure channel (not email or Slack).
3. Recipient’s CWL / staff identifier added to the authorized-operator list.
4. Recipient uses that same identifier at login.

**Deprovisioning:**

1. Remove the person from the authorized-operator list on departure or role change.
2. Rotate `APP_PASSWORD` in Railway immediately (invalidates the old secret).
3. Rotate at least once per academic term even if no one has left.

**Current holders:** estimated 2–5 program staff.

**Program action:** confirm the exact named list.

Login is rate-limited to **5 POST attempts per 15 minutes per IP** (Flask-Limiter) to slow password guessing.

### 6. Is there a mechanism to log which individual generated a report?

Shared-password authentication cannot cryptographically prove identity. The interim control is a **required operator identifier** recorded on every security-relevant event.

Audit lines (WARNING level, no survey content, no uploaded filenames) include:

- `action` (`login`, `login_failed`, `upload`, `reports_generated`, `download`, `download_all`, `discard`, `logout`)
- `operator` (the CWL / staff identifier typed at login)
- session UUID (not a personal name)
- analysis type and report count where applicable

Railway access logs additionally record source IP, timestamp, method, path, and status. Session UUIDs in download URLs correlate upload and download events. PDF filenames (which contain instructor/course names) are **not** written to application logs; analyzer stdout is discarded during processing.

Full individual accountability still requires CWL.

---

## Personal Information Handling

### 7. What personal information is in the Qualtrics export and the PDFs?

**Qualtrics exports may contain:**

- Course number, code, section, term
- Instructor / facilitator names
- Likert and usefulness ratings
- Student demographic responses
- Free-text student comments
- Testimonial consent flags
- Email addresses or names if the survey collected them

**Generated PDFs may contain:**

- Aggregated instructor- and section-level quantitative results
- Demographic breakdowns (only when n ≥ 5)
- Executive summaries (local rule-based logic; **no LLM / external AI**)
- Verbatim student comments (only when n ≥ 5, with emails, phones, and 8-digit IDs redacted)

Reports are instructor- and section-level, not program-wide aggregates.

Direct identifiers (email / phone columns) are scrubbed in memory before report generation. Contact fields are reduced to a count of respondents who provided contact information; addresses are never written into PDFs.

### 8. Does the application process free-text comments, and is re-identification considered?

Yes. Comments are processed and, when permitted, reproduced in reports.

**Implemented controls:**

1. **Minimum reporting threshold of 5 responses** (`MIN_RESPONSE_THRESHOLD`, overridable by environment variable). Below that threshold, free-text comments and demographic breakdowns are withheld and replaced with a suppression notice. Aggregated Likert tables are still produced.
2. **Identifier redaction** in comments: email addresses, phone numbers, and 8-digit identifiers are replaced with placeholders.
3. Comments continue to be reproduced **verbatim** above the threshold (after redaction), because the program uses qualitative feedback operationally. Residual re-identification risk remains (writing style, unique events, names that are not email/phone shaped). Reports should be handled as **High Risk** personal information under U1 and distributed only to the relevant instructor and program staff.

**Program action:** confirm that a floor of 5 is acceptable to the program and Privacy Matters, and that verbatim (redacted) comments remain the desired output rather than summaries.

### 9. What do generated reports contain?

A combination of:

- Aggregated quantitative results for instructors and sections
- Instructor-specific / section-specific analysis
- Verbatim comments (n ≥ 5 only, redacted as above)

They are **not** program-wide aggregate reports. The executive summary is rule-based and generated locally. No survey data is sent to an AI service or any other external API.

---

## Data Retention and Deletion

### 10. What evidence validates that files and reports are deleted?

**Implemented retention behavior:**


| Data           | When deleted                                                                                                                                               |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Uploaded CSV   | Immediately after processing, success or failure (`finally` block). Stored under a random UUID name, never the original filename.                          |
| Generated PDFs | Immediately after the user downloads a file or the ZIP (`after_this_request`). Also deleted if the user chooses “Analyze another file” (`/discard/<sid>`). |
| Orphaned files | Swept on every non-health request after `MAX_FILE_AGE_SECONDS` (default 1 hour).                                                                           |
| Container disk | Ephemeral. Any remaining `/tmp` data is destroyed on Railway restart or redeploy.                                                                          |


End-to-end deletion of the uploaded CSV after processing was previously tested. Download-triggered deletion is implemented in `download_file` and `download_all`.

No database, object storage, or backups exist.

### 11. Could personal information appear in logs, monitoring, temp files, backups, or crash reports?

**Application logs:** filenames, survey rows, and exception messages are not logged. Unhandled errors record only the exception **type** name. Analyzer `print()` output (which can include instructor names) is redirected to an in-memory buffer and discarded. Gunicorn runs at `warning` with `--capture-output`. `sys.tracebacklimit = 0` in production.

**Railway access logs:** IP, timestamp, method, URL path (session UUIDs only), status. No survey body. Railway retains HTTP/application logs **7 days on Hobby** and **30 days on Pro** ([logs documentation](https://docs.railway.com/observability/logs)). Workspace audit logs: 48 hours (Hobby) or 30 days (Pro).

**Program action:** record the project’s actual plan and region in `pia/Remaining_Actions.md`.

**Temp files:** `/tmp/ci_uploads` and `/tmp/ci_results` during an active session only.

**Not used:** analytics, APM, Sentry, error-reporting SaaS, database backups.

### 12. What happens if processing fails, the server crashes, or the user leaves?

- **Processing failure:** CSV deleted in `finally`; generic user error; no traceback shown.
- **Server crash:** Railway restarts the container; `/tmp` is empty.
- **User leaves mid-run:** processing may finish server-side; CSV still deleted; leftover PDFs are removed by download/discard, the 1-hour sweep, or container restart.

### 13. Was a development or staging environment used, and does it hold real data?

Development is local on the developer’s workstation. There is a **single** Railway service (production). No separate staging environment.

The repository includes generators for **synthetic** sample PDFs (`generate_sample_pdfs.py`, `generate_blank_sample_pdfs.py`). `.gitignore` and `.dockerignore` exclude CSV/PDF/`data/` content. Git history has not contained survey CSVs or report PDFs.

On 2026-09-07, Qualtrics CSV copies and a derived summary that had been kept under `data/` and related paths on the developer workstation were overwritten and deleted from the project tree.

**Program action:** confirm Trash, Time Machine, and personal cloud copies are also gone, and that no exports remain after handover.

---

## Hosting and Architecture

### 14. Alignment with UBC Information Security Standards

The original build did not include a formal ISS mapping. Controls now in place:


| Theme            | Control                                                                                                                                                   |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Transmission     | HTTPS (Railway) + HSTS                                                                                                                                    |
| Authentication   | Shared secret, constant-time compare, fail-closed, operator identifier, 2-hour session, secure / HttpOnly / SameSite cookies, session-fixation protection |
| Authorization    | Login required on upload/download; analysis-type allow-list                                                                                               |
| Input validation | CSV-only, 50 MB cap, UUIDv4 session IDs, path-traversal checks                                                                                            |
| Logging          | Audit events without PI content; traceback suppression                                                                                                    |
| Least retention  | No persistent store; delete-after-download                                                                                                                |
| Third parties    | No CDNs, analytics, AI, email, or APM; assets self-hosted; CSP `default-src 'self'`                                                                       |
| Secrets          | Railway env vars only; `SECRET_KEY` required in production                                                                                                |


**U1 classification:** Qualtrics exports and generated PDFs are **High Risk** personal information (FIPPA). The service is a **Medium Risk** electronic service (limited staff users, small annual volume, short data lifetime). The full standard-by-standard mapping is in `pia/Remaining_Actions.md`.

**Program action:** Faculty ISO / UBC Cybersecurity accept that mapping.

### 15. Architecture / data-flow diagram

```mermaid
flowchart TD
    staff[UBC staff browser]
    edge[Railway edge / proxy]
    app[Gunicorn to Flask - 1 worker]
    login[Session cookie - HttpOnly Secure SameSite 2h]
    tmpcsv["/tmp/ci_uploads/uuid.csv"]
    analyze[Local pandas and ReportLab - no outbound APIs]
    pdfs["/tmp/ci_results/session-uuid PDFs"]
    goneCSV[CSV deleted]
    gonePDF[PDFs deleted]

    staff -->|HTTPS TLS HSTS| edge
    edge -->|X-Forwarded via ProxyFix| app
    app -->|password plus operator ID| login
    app -->|POST /upload CSV max 50MB| tmpcsv
    tmpcsv --> analyze
    analyze --> pdfs
    tmpcsv -->|finally: delete immediately| goneCSV
    pdfs -->|GET /download or /download-all| staff
    pdfs -->|delete after download| gonePDF
    pdfs -->|sweep after 1h or container restart| gonePDF
```



**Data flow (text, if the diagram does not render):**

1. UBC staff open the site over HTTPS (TLS + HSTS).
2. Railway’s proxy forwards the request to Gunicorn → Flask (one worker).
3. The user signs in with the shared password and their CWL / staff identifier.
4. `POST /upload` accepts a CSV of at most 50 MB and writes it to `/tmp/ci_uploads/<uuid>.csv`.
5. Analysis runs locally (pandas + ReportLab). No outbound APIs.
6. PDFs are written to `/tmp/ci_results/<session-uuid>/`.
7. The CSV is deleted in a `finally` block as soon as processing ends.
8. Staff download PDFs; files are deleted after download, after discard, after one hour, or when the container restarts.

**Retention summary:** uploaded CSV deleted immediately after processing; generated reports deleted after download, discard, 1-hour sweep, or restart; no database, object storage, backups, or outbound data transfers.

### 16. Railway region, Canadian residency, and SOC 2

Railway Metal regions currently available: US West (California), US East (Virginia), EU West (Amsterdam), Southeast Asia (Singapore). **Railway does not offer a Canadian region.**

BC FIPPA (as amended by Bill 22) no longer requires storage exclusively in Canada, but a PIA is still required, and storage of sensitive personal information outside Canada needs a **risk-benefit analysis** (drafted in `pia/Remaining_Actions.md`).

Mitigations for this deployment:

- Data exists on Railway only for minutes (upload → process → download → delete)
- No persistent volume, database, or backup
- Railway is SOC 2 Type II and SOC 3 certified
- Railway publishes a DPA (GDPR) and a Trust Center for the SOC 2 report

**Program action:**

1. Confirm the current service region in the Railway dashboard and record it in `pia/Remaining_Actions.md`.
2. Request Railway’s SOC 2 Type II report from the [Trust Center](https://trust.railway.com).
3. Execute Railway’s [Data Processing Agreement](https://railway.com/legal/dpa).
4. Obtain the subprocessor list.
5. Confirm log storage location / retention (Hobby: 7 days; Pro: 30 days).
6. If Privacy Matters does not accept US/EU ephemeral processing of High Risk course-evaluation data, move hosting to UBC-managed infrastructure (for example UBC Cloud / Azure Canada) before production sign-off.

### 17. Can Railway staff or subcontractors access application data?

As the infrastructure provider, Railway (and its datacenter operators) have the technical ability to access running containers, ephemeral filesystems, and logs. There is no application-level encryption that would prevent access **while data is being processed**.

This residual risk is mitigated by the very short lifetime of the data, the absence of a stored dataset, and contractual confidentiality via the DPA.

**Program action:** review Railway’s DPA, confidentiality terms, and support access controls and attach them to this PIA.

### 18. Third-party services?

Code review confirms the application does **not** use analytics, telemetry, external APIs, AI/LLM services, email providers, or third-party monitoring / error reporting. Front-end assets are self-hosted. CSP restricts loading to `'self'`.

The only external service is **Railway** and its infrastructure.

---

## Security Controls and Incident Response

### 19. Has CourseInsights undergone security review?

No external penetration test has been completed.

Work completed in-repo (2026-09-03 and 2026-09-07): a code-level security pass covering authentication, sessions, logging, retention, headers, third-party resource loading, rate limiting, operator audit IDs, small-n suppression, identifier redaction, delete-after-download, pinned dependencies, Dependabot, pip-audit, and CodeQL.

**Program action:** request a review by UBC Cybersecurity before production sign-off. Push the security workflow so Actions and Dependabot run on the private repository.

### 20. Technical security controls and secret management

**In place:**

- HTTPS + HSTS, CSP, X-Frame-Options DENY, X-Content-Type-Options, Referrer-Policy, Cache-Control no-store, Permissions-Policy
- Shared-password authentication with constant-time compare; fail-closed if unset
- Required operator identifier; 2-hour permanent sessions; session cleared on login
- Secure / HttpOnly / SameSite cookies
- Login rate limiting (5 / 15 minutes / IP)
- CSV-only upload, analysis-type allow-list, 50 MB cap
- UUID session IDs and path-traversal protection on downloads
- Production Gunicorn, `debug=False`, traceback suppression
- `APP_PASSWORD` and `SECRET_KEY` as Railway environment variables only (`SECRET_KEY` is mandatory in production)
- No external API credentials

**Not in place:** dedicated WAF (Railway has no default WAF; Cloudflare in front is optional), CWL SSO.

### 21. Source control, privileged access, and incident audit records

Source is in a **private** GitHub repository (`chhaviiiii/CPP`). The Work Learn developer is currently the sole GitHub admin. Dependabot vulnerability alerts are enabled. Branch protection on `main` is not yet enabled (it needs a second UBC owner before required reviews are practical).

**Available audit records:**

- GitHub commit history and Actions (once the security workflow is pushed)
- Railway deployment history and HTTP access logs
- Application AUDIT lines (operator identifier + action + session UUID)

**Program action:**

- Minimize GitHub access; enable branch protection on `main` after a UBC co-owner exists; require PR review
- Transfer the repo to a UBC-managed GitHub org/account
- Enumerate Railway administrators; require MFA; transfer the Railway project to a UBC-owned account at handover

---

## Changes implemented for this review (2026-09-07)


| #   | Change                                                                                                                               | Questions |
| --- | ------------------------------------------------------------------------------------------------------------------------------------ | --------- |
| 1   | Operator identifier required at login; AUDIT log lines without filenames or survey content                                           | 5, 6      |
| 2   | Flask-Limiter on `/login` (5 attempts / 15 minutes / IP)                                                                             | 20        |
| 3   | Reports deleted immediately after download or discard; 1-hour sweep on every request                                                 | 10, 12    |
| 4   | Small-n suppression (n < 5): withhold comments and demographics                                                                      | 8, 9      |
| 5   | Email / phone / 8-digit ID redaction; contact columns reduced to a count                                                             | 7, 8, 11  |
| 6   | Analyzer stdout discarded during web processing; gunicorn `--log-level warning --capture-output`; `tracebacklimit = 0` in production | 11        |
| 7   | Pinned `requirements.txt`; Dependabot; pip-audit + CodeQL workflow                                                                   | 2, 19     |
| 8   | `SECRET_KEY` required in production; 2-hour session lifetime                                                                         | 20        |
| 9   | Architecture diagram (this document)                                                                                                 | 15        |


Remaining **program actions** (ownership transfer, CWL for production, Railway DPA / SOC 2 / region, named password holders, volume confirmation, leftover copies outside this project tree, UBC Cybersecurity review) are listed with templates in `[pia/Remaining_Actions.md](pia/Remaining_Actions.md)`.