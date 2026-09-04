# CourseInsights — Privacy & Security Assessment Responses

Prepared 2026-09-03. Answers describe the application as deployed on Railway
(`app.py`, `survey_analyzer.py`, `comprehensive_course_section_analysis.py`).
Items marked **[ACTION]** need a decision or confirmation from UBC/the program;
items marked **[FIXED]** were changed in the codebase as part of this review
(see "Changes made in this review" at the end).

---

## Solution Ownership and Governance

**1. Ownership / operational responsibility**
Currently the application was built and is maintained by a Work Learn student
developer (Chhavi Nayyar). Ownership has **not** yet formally transitioned to a
permanent UBC employee or team. **[ACTION]** A permanent owner (e.g., the program
manager or a Faculty/Departmental IT contact) must be named as accountable for
operation, maintenance, patching and the Railway/GitHub accounts before this is
treated as a production service. Recommend documenting this in a one-page
service-owner agreement.

**2. Ongoing operational use / support process**
The tool is intended for recurring use each term when course-evaluation data is
released. Today there is no formal SLA. **[ACTION]** Define: who applies
dependency/security updates and on what cadence (recommend monthly review of
`requirements.txt` + `pip-audit`, and applying Railway platform updates as
released), who is contacted for outages, and an annual review of the PIA.
Dependencies are pinned by minimum version in `requirements.txt`; recommend
moving to fully pinned versions plus Dependabot on the GitHub repo.

**3. Volume / file sizes**
The application processes one Qualtrics CSV export per run and generates a batch
of PDF reports. Typical inputs are a single term's course evaluations for the
program — on the order of hundreds to low thousands of survey responses per file.
The application enforces a hard upload limit of **50 MB** (`MAX_CONTENT_LENGTH`),
which is far above any realistic Qualtrics export for this use. No data is
retained between runs, so there is no growing datastore. **[ACTION]** Confirm the
expected annual record count with the program (estimate: ~2–4 files/year,
~1,000–5,000 responses/year total).

---

## Administration & Access Control

**4. CWL integration vs. shared password**
CWL/SSO integration was **not** implemented. A single shared application password
(`APP_PASSWORD` environment variable) was chosen because the tool was built as a
lightweight Work Learn project without access to UBC's CWL/Shibboleth
integration, which requires a sponsored application registration and IST
involvement. **[ACTION]** For a production service, CWL (via UBC's SAML/OIDC
broker) is the recommended path and would resolve items 5 and 6. If the shared
password is retained short-term, it should be treated as an interim control with
a documented plan to move to CWL.

**5. Shared password management**
The password is stored only as a Railway environment variable (not in source
control, not in the image). It is distributed manually by the developer to
program staff who need access. There is currently **no formal rotation or
deprovisioning schedule**. **[ACTION]** Provide a provisioning/deprovisioning
plan, e.g.:
- Access request approved by the service owner; password shared via a UBC-approved
  secret channel (not email/Slack).
- Rotate the password every term and immediately when any holder leaves the
  program or changes role.
- Maintain a named list of current holders (estimate today: a small number,
  ~2–5 program staff — confirm exact count).
- Rotation = update the Railway variable; all existing sessions are invalidated on
  next login because the new value no longer matches.

**6. Individual accountability / logging**
With a shared password the application itself **cannot attribute an action to a
named individual** — this is a known limitation of the shared-secret approach.
What is available: Railway's HTTP access log records timestamp, source IP and
request path for every request (including uploads and downloads), retained per
Railway's platform log retention. Session UUIDs in download URLs let a specific
upload/report batch be correlated across log lines. This supports
"what happened and from where" but not "who". Full individual accountability
requires CWL (item 4). **[FIXED]** Application-level logging was reduced so that
logs no longer contain uploaded file names or survey data (see changes below);
the access log (IP + timestamp + path, no PII) is deliberately retained as the
incident-investigation trail.

---

## Personal Information Handling

**7. PI elements in Qualtrics exports and PDF reports**
The Qualtrics CSV export can contain: course/section/instructor identifiers
(course number, section, course code, term), **instructor (facilitator) names**,
Likert-scale responses, course-component usefulness ratings, student demographic
selections (background information), free-text student comments, and a flag for
students willing to be contacted for testimonials (which may include a name/email
if the survey collected it). The generated PDF reports contain: aggregated
statistics per instructor/section, the executive summary, demographic breakdowns,
and **verbatim student comments**. Reports are organised by instructor and by
section, so they are effectively **instructor-level** documents.

**8. Free-text comments / re-identification risk**
Yes — the application processes and reproduces free-text student comments
verbatim in the reports. There is a real re-identification risk in small classes
(a comment may name a TA, reference a unique circumstance, or be identifiable by
writing style to someone who knows the cohort). The application does **not**
currently redact names, suppress comments below a minimum response threshold, or
scan for identifiers. **[ACTION]** Decide on a small-n rule (common practice:
suppress or aggregate free-text and demographic breakdowns when a
section/instructor has fewer than 5 responses) and whether comments should be
reproduced verbatim at all, or summarised. This can be added to
`survey_analyzer.py` / `comprehensive_course_section_analysis.py` once the
threshold is agreed.

**9. Report contents — individual vs aggregate**
Reports contain a **combination**: aggregated quantitative results per
instructor/section **plus** raw verbatim student comments for that
instructor/section. They are individual-instructor-level documents, not
program-wide aggregates. The "AI-based summary" referenced in project materials
is a **rule-based** summary generated from threshold logic in
`generate_executive_summary()` — no large language model or external AI service
is involved, and no data leaves the server for summarisation.

---

## Data Retention and Deletion

**10. Evidence that data is deleted after processing**
Design: the application holds data only for the duration of one processing run.
- The uploaded CSV is written to `/tmp` under a random name and deleted in a
  `finally` block as soon as processing finishes — success **or** failure.
  **[FIXED]** (previously it was only deleted on the success path).
- Generated PDFs are written to a per-session folder in `/tmp`. On the **next**
  upload, `clear_all_sessions()` wipes all upload and results folders before
  processing.
- **[FIXED]** A time-based sweep (`sweep_stale_files()`, default 1 hour, via
  `MAX_FILE_AGE_SECONDS`) now runs on each upload and removes any orphaned
  upload/result older than the threshold, so a crash or an abandoned session no
  longer leaves data on disk indefinitely.
- Railway containers use an ephemeral filesystem: on every redeploy/restart the
  `/tmp` contents are destroyed entirely.
Testing performed for this review: an end-to-end upload was run and confirmed
that the raw CSV is removed immediately and only the current session's report
folder remains. **[ACTION]** Formalise this as a documented test run each term,
and confirm whether reports should be deleted immediately after the user
downloads them rather than at next-upload (a stricter option that can be added).

**11. PI in logs, monitoring, temp files, backups, crash reports**
- **Application logs:** **[FIXED]** No longer log uploaded file names, request
  paths beyond method, exception messages, or tracebacks. Only error *type* names
  and generic status lines are logged. Errors shown to the user are now generic
  ("Error processing file…") and no longer echo exception text that could contain
  a data row.
- **Railway platform logs:** contain HTTP access lines (IP, timestamp, method,
  path, status). Paths include opaque session UUIDs but no names or survey
  content. Retained per Railway's retention policy.
- **Temp files:** only the transient `/tmp` files described in item 10.
- **Backups:** none — the application has no database and Railway is not
  configured with a volume or backups for this service.
- **Crash reports:** no third-party crash-reporting/APM tool is integrated
  (no Sentry, no analytics — confirmed by code inspection). A crash produces a
  stack trace in the Railway error log; **[ACTION]** because a Python traceback
  can include a data value from the row being processed, recommend confirming
  Railway log retention and, if required, configuring the gunicorn error log to
  suppress tracebacks in production.

**12. Failure / crash / early exit**
- Processing failure: caught; the raw CSV is deleted in the `finally` block; the
  user sees a generic error; partial outputs are removed on the next upload and
  by the stale-file sweep.
- Server crash: the container restarts with a fresh, empty `/tmp`.
- User navigates away before completion: the request either completes
  server-side (CSV still deleted in `finally`) or is interrupted; any residue is
  removed by `clear_all_sessions()` on the next upload or by `sweep_stale_files()`
  after `MAX_FILE_AGE`.

**13. Dev/test/staging environments**
Development was done locally on the developer's machine. **[ACTION]** Confirm and
document: (a) there is a single Railway service (production) with no separate
staging environment, and (b) local development uses only the synthetic/blank
sample files generated by `generate_blank_sample_pdfs.py` /
`generate_sample_pdfs.py` and **not** real course-evaluation data. Any real CSVs
held locally on the developer's machine for past testing should be securely
deleted and confirmed, and local copies must not be retained after handover. The
repository is configured to never commit CSV/PDF/`data/` content
(`.gitignore`), and a check of the Git history confirms no survey data or PDFs
have ever been committed.

---

## Hosting and Architecture

**14. Alignment with UBC Information Security Standards**
The application was built by a Work Learn student without a formal security
review against UBC ISS. Controls that *are* in place: HTTPS-only (enforced by
Railway + HSTS), authentication gate, no persistent storage of PI, no third-party
data sharing, security headers, input validation on upload type and session IDs,
path-traversal protection on downloads. **[ACTION]** A formal mapping against the
relevant UBC ISS (particularly U1 Serious/High-risk information handling, access
control, logging, secure development, and third-party/cloud hosting standards)
should be completed with the Faculty ISO / UBC Privacy Matters / Cybersecurity,
and the outcome attached to this PIA. Data classification for course-evaluation
data with verbatim comments should be confirmed (likely "Confidential").

**15. Architecture / data-flow diagram**
```
[UBC staff browser]
   | HTTPS (TLS, HSTS)
   v
[Railway edge / proxy]  --X-Forwarded-* --> handled by ProxyFix
   |
   v
[Gunicorn -> Flask app.py]  (1 worker, Railway container)
   |
   |-- POST /upload:
   |     1. auth check (shared password session)
   |     2. validate: extension == .csv, analysis_type in allow-list, size <= 50MB
   |     3. sweep stale files; clear previous session folders
   |     4. save CSV to /tmp/ci_uploads/<uuid>.csv  (ephemeral container disk)
   |     5. survey_analyzer / comprehensive_course_section_analysis:
   |        parse with pandas -> compute aggregates -> ReportLab PDFs
   |        written to /tmp/ci_results/<session-uuid>/
   |     6. DELETE /tmp/ci_uploads/<uuid>.csv  (finally block)
   |
   |-- GET /download/<session-uuid>/<file>  -> streams one PDF from /tmp
   |-- GET /download-all/<session-uuid>     -> zips session folder in memory, streams
   |
   v
[PDF reports downloaded to staff machine]

Retention in /tmp:
  - raw CSV: deleted immediately after processing (finally)
  - PDFs: deleted at next upload (clear_all_sessions) or after MAX_FILE_AGE
          (sweep_stale_files, default 1h), or on any container restart/redeploy
No database. No object storage. No backups. No outbound network calls.
```
**[ACTION]** Turn the above into a diagram for the PIA package (happy to produce
one).

**16. Railway region / country / SOC 2**
**[ACTION]** This must be confirmed with Railway and documented. Railway runs on
Google Cloud Platform and offers region selection; the deploying account must
verify the service's region is a **Canadian** GCP region (e.g. `northamerica-
northeast1` / Montréal or `northamerica-northeast2` / Toronto) and that no
build/runtime/log processing occurs outside Canada. Request Railway's SOC 2
Type II report (Railway publishes a Trust Center / security page and provides
SOC 2 under NDA to customers) and their subprocessor list, and attach both.
If a Canadian region or the necessary contractual assurances cannot be
confirmed, hosting should be reconsidered (e.g., UBC-managed infrastructure or a
Canadian-region PaaS).

**17. Railway staff / subcontractor access**
**[ACTION]** Confirm with Railway. As the infrastructure provider, Railway (and
its cloud subprocessor, GCP) technically has the ability to access the running
container, its ephemeral filesystem and its logs for operational/support
purposes. There is no application-level encryption that would prevent this while
data is being processed in memory/`/tmp`. This should be covered by Railway's
DPA and confidentiality terms — obtain and attach the DPA. This residual risk is
mitigated by the very short data lifetime (minutes) and the absence of any stored
dataset.

**18. Third-party services / APIs / analytics / logging / email**
Code inspection confirms:
- **No** analytics (no Google Analytics, no telemetry).
- **No** external API calls of any kind (no LLM/AI API, no outbound HTTP) — the
  "AI summary" is local rule-based logic.
- **No** email provider.
- **No** third-party error/APM service (no Sentry).
- **[FIXED]** Front-end assets (Bootstrap, Font Awesome, Google Fonts) were
  previously loaded from public CDNs (jsDelivr, Cloudflare cdnjs, Google Fonts),
  which exposed each visitor's IP/User-Agent to those third parties. These are now
  **self-hosted** from the application's own `static/vendor/` directory and a
  Content-Security-Policy restricts all resource loading to `'self'`.
- The only remaining third party is **Railway** (hosting) and, transitively, its
  cloud provider.

---

## Security Controls & Incident Response

**19. Security review / pen test / code review**
No formal external security review, penetration test or independent code review
has been performed. The work done for this review (2026-09-03): a code-level
security pass of the Flask application and analysis modules, with fixes applied
(see below). **[ACTION]** Before production sign-off, request a review by UBC
Cybersecurity (they offer application security assessments for UBC-sponsored
apps) or a lightweight third-party assessment. Enable GitHub Dependabot +
CodeQL on the repository and run `pip-audit` in CI.

**20. Technical controls; secret management**
In place:
- **HTTPS enforced** by Railway; **HSTS** header (`max-age=31536000;
  includeSubDomains`) **[FIXED]**.
- **Content-Security-Policy** locking scripts/styles/fonts/images to `'self'`
  **[FIXED]**; plus `X-Content-Type-Options`, `X-Frame-Options: DENY`,
  `Referrer-Policy: no-referrer`, `Cache-Control: no-store`.
- **Authentication**: shared-password gate, now using a constant-time comparison
  (`secrets.compare_digest`) and **fail-closed** if no password is configured
  **[FIXED]**; session fixation avoided by clearing the session on login
  **[FIXED]**.
- Session cookies: `HttpOnly`, `SameSite=Lax`, `Secure` on Railway.
- **Input validation**: upload restricted to `.csv`, `analysis_type` allow-list,
  50 MB cap, session IDs validated against a strict UUIDv4 regex,
  path-traversal check on all download paths (`safe_session_path`).
- Single gunicorn worker, 300s timeout, `debug=False` in production.
- **Secrets**: `SECRET_KEY` and `APP_PASSWORD` are Railway environment variables
  only — not in source, not in the container image, not in logs. No API keys
  exist (no external services). `.gitignore` / `.dockerignore` exclude data,
  PDFs, CSVs and `.git`.
Not in place / **[ACTION]**: no web application firewall (Railway does not
provide one by default — consider Cloudflare in front), no automated
vulnerability scanning in CI yet, no rate-limiting on the login route
(recommend adding Flask-Limiter to slow password guessing).

**21. Source control, access, and audit records**
- Source code is in a **GitHub** repository. **[ACTION]** Confirm the repo is
  **private**, list who currently has push/admin access, and reduce to the
  minimum (service owner + developer during handover). Enable branch protection
  on `main` and require review for changes.
- **Deploy access**: whoever holds the Railway project login can deploy and can
  read/modify environment variables (the shared password, `SECRET_KEY`).
  **[ACTION]** Enumerate Railway account members; enable 2FA on all of them;
  transfer the Railway project to a UBC-owned account at handover.
- **Administrative access** today: the Work Learn developer holds GitHub owner
  and Railway owner. This is the single largest governance gap and must be
  transitioned (item 1).
- **Audit records available for an incident**: GitHub commit history + Actions
  deploy history; Railway deployment history and HTTP access logs (IP,
  timestamp, path, status); application error logs (error type only, post-fix).
  There is **no** per-user action log inside the app (shared password — item 6).

---

## Changes made in this review

Code changes (in `app.py`, `templates/base.html`, new `static/vendor/`):

| # | Change | Questions addressed |
|---|--------|---------------------|
| 1 | Raw uploaded CSV now deleted in a `finally` block (success and failure) and stored under a random name, never the original filename | 10, 11, 12 |
| 2 | New `sweep_stale_files()` removes orphaned uploads/results older than `MAX_FILE_AGE_SECONDS` (default 1h) on each request | 10, 12 |
| 3 | Logging reduced to `WARNING`; removed per-request path logging, filename logging, exception messages and tracebacks; user-facing errors made generic | 6, 11 |
| 4 | Removed the undocumented `/test` diagnostic route | 20 |
| 5 | Login uses `secrets.compare_digest` (constant-time) and the app **fails closed** when `APP_PASSWORD` is unset; session cleared on login | 5, 20 |
| 6 | Added `Strict-Transport-Security` and `Content-Security-Policy` headers | 14, 20 |
| 7 | Bootstrap, Font Awesome and fonts self-hosted from `static/vendor/`; removed all CDN / Google Fonts requests | 11, 18 |

Remaining work is the **[ACTION]** items above — these are governance,
contractual (Railway region/SOC 2/DPA), and policy decisions (small-n
suppression, CWL, ownership transfer) that cannot be resolved in code alone.
