# PIA03746 — PIA Self-Assessment answers

Use these answers for the current CourseInsights architecture. Entries marked
**owner confirmation required** must not be guessed.

## 1 — Project Overview

**Brief overview of project scope and objectives**

CourseInsights is a restricted-access web application used by UBC Continuing
and Professional Programs (CPP) to convert existing Qualtrics
course-evaluation CSV exports into instructor- and section-level PDF reports.
Its objective is to reduce manual report preparation while applying consistent
privacy controls, including minimum-count suppression, direct-identifier
redaction, access controls, data minimization, and short server-side retention.
Analysis is performed locally in the application using deterministic Python
code; no external AI/LLM service is used. The application has no database,
persistent volume, analytics, email service, or application backup.

**VP Executive Unit**

VP Academic and Provost

**Faculty / Department and responsible work area**

UBC Continuing and Professional Programs (CPP), within the VP Academic and
Provost portfolio. CPP program staff are responsible for obtaining approved
Qualtrics exports, operating CourseInsights, reviewing the resulting reports,
and distributing them only to the relevant instructors/facilitators and
authorized program staff. A Faculty/Departmental IT or other designated UBC
technical operator must be formally named for hosting, patching, access, and
incident response.

**Owner**

Neha Shivhare — CourseInsights business owner. The owner is accountable for
access approvals, accepted residual risks, report handling/retention,
term-based password rotation, annual PIA review, and ongoing SC14 compliance.
**Owner role/title and written acceptance still require confirmation.**

**Reason for Risk Assessment**

New Process or System

**Target Go-Live Date**

9 September 2026 for the current limited pilot deployment. Ongoing institutional
production use is conditional on PIA, Privacy Matters, Faculty ISO, vendor, and
Cybersecurity approval.

**Project Budget Sizing**

Small — under $3,500

**Target Procurement Date**

Not applicable / already provisioned as a small pilot subscription.
**If the form enforces a date, the owner must enter the actual Fly.io
subscription/procurement date; it cannot be established from the source
repository.**

**Category of Service**

Survey and Feedback Tools

## 2 — Information Profile

**Does the project or system handle Personal Information?**

Yes

**Data elements that could be considered PI**

- course, course code/number/title, section, term, and survey dates;
- instructor/facilitator name and instructor-identifiable evaluation results;
- student rating-scale and usefulness responses;
- free-text student comments, which can contain names, events, writing patterns,
  email addresses, telephone numbers, IP addresses, or identifiers;
- student demographic responses, including employment, education, funding,
  affiliation, job-title, motivation, and related survey fields;
- contact/testimonial response indicators;
- Qualtrics metadata that may include response ID, recipient name/email, IP
  address, external reference, and location metadata (these fields are removed
  in memory before analysis where not required);
- the typed CWL/staff identifier of the staff operator, random session/report
  identifiers, timestamps, and security audit events; and
- generated instructor- and section-level PDF reports.

The application enforces privacy suppression for sparse free text and
demographic cells and performs limited pattern-based redaction. Residual
re-identification risk remains in eligible verbatim comments.

**Risk category**

Select **Other PI**. Do not select Very High Risk based on the intended export.
CourseInsights does not require government identifiers, SIN, passport or
driver's-licence numbers, bank/payment data, biometrics, date of birth, or
health information. Upload instructions must prohibit those fields.

**What the PI will be used for**

PI is used to group existing course-evaluation responses by instructor/course
section and generate aggregate quantitative results, eligible redacted
comments, demographic summaries, and deterministic program-review summaries.
The reports support course delivery, instructor feedback, and program quality
improvement. They must be reviewed by authorized staff and must not be the sole
basis for an employment, discipline, compensation, or performance-management
decision.

**Estimated Students and Alumni**

1,001–10,000 (current estimate is approximately 1,000–5,000 survey responses
per year; owner confirmation required)

**Estimated Employees and Faculty**

1–1,000

**Estimated External Third-Party Individuals**

0

**PI collected directly from individuals**

No — CourseInsights does not conduct the survey.

**PI collected from another UBC data repository**

Yes

**PI collected from an external source**

No

**How PI is obtained/collected**

Students provide course-evaluation responses through UBC's existing Qualtrics
survey process. Authorized CPP staff export an approved CSV from the UBC
Qualtrics repository and upload it over HTTPS to CourseInsights. CourseInsights
temporarily writes the upload under a random UUID, validates and processes it
inside the Toronto Fly.io Machine, deletes the CSV immediately after
processing, and makes generated reports available only to the authenticated
operator. Server-side reports are removed when a download response is prepared,
on discard, within one hour, or on Machine replacement/restart.

**PI made available to another UBC unit**

No, based on the current CPP-only process. If reports will be distributed to an
instructor whose appointment is managed by another UBC unit, change this answer
to **Yes** and name that unit.

**PI made available to third parties**

Yes. Fly.io is the infrastructure service provider and can technically access
the running workload, ephemeral filesystem, request/application logs, and
support/control-plane metadata. No survey data is intentionally disclosed to
another external recipient, AI provider, analytics provider, email service, or
monitoring service.

**PI made available to students or the public**

No

**Will PI be accessed or viewed from outside Canada?**

Select **Yes** if the form only permits Yes/No. The application Machine and
ephemeral workload storage are configured in Toronto (`yyz`), but Fly.io has
not yet contractually confirmed that support personnel, logs, build systems,
subprocessors, and control-plane data are restricted to Canada. This is a
potential/administrative access answer, not a statement that reports are
deliberately sent outside Canada.

**Groups with whom PI will be shared and why**

Relevant instructors/facilitators receive their applicable reports for
course-delivery feedback. Authorized CPP program staff access reports for
program quality review and administration. The named technical operator may
access operational metadata when necessary for support but should not inspect
survey content unless incident handling requires it. Fly.io and its applicable
subprocessors may have technical infrastructure/support access as described
above. Reports are not shared with students, the public, or unrelated UBC
staff.

**Related PIA assessment**

Related services/assessments include UBC's existing Qualtrics survey
environment and any applicable enterprise assessment for Qualtrics. This
submission should also reference the Fly.io vendor/privacy/security assessment,
agreement/DPA, SOC 2 Type 2 report, current subprocessor list, and written
residency/support-access response when obtained. CourseInsights assessment
identifier: PIA03746.

**Payment information**

No

## 3 — Enterprise Risk Profile

**Could compromise have broader impacts?**

Yes

**Impact if compromised**

Unauthorized disclosure or alteration could expose identifiable student
comments and demographic responses, harm instructors' professional reputation
and relationships with students/alumni, undermine confidence in the
course-evaluation process, lead to inappropriate program or employment
decisions, interrupt term-based reporting, and create privacy, contractual,
incident-response, and reputational consequences for CPP and UBC. Availability
loss would delay reporting but would not interrupt core teaching systems.

**Severity**

Moderate. This is consistent with the proposed Medium Risk Electronic Service
classification and High Risk PI classification, subject to Faculty ISO and UBC
Cybersecurity confirmation. “Minor” understates the confidentiality impact of
identifiable evaluation comments and instructor-specific reports.

## 4 — Authenticated Access

**Method of Authentication / Login**

Select **Proprietary**, not CWL/EAD.

**Additional authentication notes**

CourseInsights currently uses a Fly.io-managed shared application password plus
a required typed CWL/staff identifier. The typed identifier is recorded for
audit correlation but is not verified by CWL and does not prove identity.
Controls include constant-time password comparison, five attempts per 15
minutes per IP, CSRF protection, secure/HttpOnly/SameSite cookies, fixed
two-hour sessions, password-rotation session invalidation, and session-bound
result authorization. CWL SSO is the required target for ongoing production
use and must be sponsored/registered by the business owner through UBC identity
services.

**Number of Authenticated Users**

1–10 (current estimate: 2–5 authorized CPP staff)

**Number of users with access to other users' PI**

1–10

**Login Communities**

Select only **Employee / Faculty**. Do not select Former Employee, Student,
Alumni, Third Party / External / Public, or Guest.

**Number of Administrator or Privileged Users**

1–10

**Additional access notes**

The business owner approves and maintains the named authorized-user list
outside the application. The shared password is distributed only through an
approved secure channel, rotated each academic term and immediately after a
holder leaves or changes role, and never stored in source code. Production
GitHub and Fly.io administration is currently held in developer-controlled
accounts pending transfer to UBC-managed accounts. GitHub `main` has required
security checks, pull-request review, linear history, conversation resolution,
and force-push/deletion protection; administrator enforcement awaits a second
UBC-managed owner.

## 5 — Access and Storage

**PI processed from**

Service provider (within Canada), with the qualification below.

**Production data stored at**

Service provider (within Canada), for the live ephemeral workload only.

**Backups, remote copies, etc. stored at**

Select **No backups / not applicable** if available. Do not select “Service
provider (within Canada).” CourseInsights has no application backup, database,
object store, or persistent volume. Source exports remain governed by
Qualtrics/UBC records practices, and downloaded reports are stored on approved
UBC-managed endpoints/repositories under the business owner's retention
procedure.

**Technical, operational, customer support teams located**

Select **Outside Canada / Multiple locations / Unknown**—whichever the form
offers. Do not select “Within Canada” unless Fly.io contractually confirms it.

**Additional access and storage information**

The production application runs on one Fly.io Machine configured in Toronto,
Canada (`yyz`). Uploaded CSVs and generated reports exist only on the Machine's
ephemeral filesystem during processing/download and are not written to a
database, object store, Fly Volume, or application backup. CSVs are deleted
immediately after processing. Server-side reports are deleted when a download
response is prepared, on discard, within one hour, or on Machine
replacement/restart. HTTPS/HSTS protect transmission.

Toronto Machine placement does not establish that Fly.io logs, build
infrastructure, support access, control-plane metadata, or all subprocessors
remain in Canada. The owner must obtain the applicable Fly.io agreement/DPA,
SOC 2 Type 2 report, subprocessor list, and written answers about residency,
support access, retention, and any AI-assisted log processing. Downloaded
reports and original Qualtrics exports are outside CourseInsights retention and
must follow the approved UBC report-handling/records schedule.

Historical survey/report objects were removed from every Git branch. GitHub's
read-only pull-request refs still require a GitHub Support purge; this is
documented as an incident/remediation item and is not part of the intended
production data flow.

**Mobile application**

No

## 6 — Confirmation

**Complete and accurate confirmation**

Select **No for now**. Change to **Yes** only after:

1. Neha Shivhare confirms her role/title, ownership, volumes, go-live, and any
   procurement date required by the form;
2. the responsible CPP organizational description is confirmed;
3. Fly.io/vendor residency, support, DPA/agreement, subprocessor, and assurance
   evidence is received and reflected in section 5;
4. GitHub Support confirms pull-ref/cache purge and fresh-mirror verification
   passes;
5. the approved report repository, recipients, retention, backup treatment,
   and destruction procedure are signed; and
6. the business owner confirms whether reports cross UBC unit boundaries.

Selecting Yes before those facts are confirmed would make the submission
inaccurate.
