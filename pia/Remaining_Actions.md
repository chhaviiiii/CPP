# CourseInsights — remaining PIA close-out actions

Use this with `PIA_Security_Responses.md`. The 21 questionnaire items are answered.
This file is the work that still needs a named UBC person, a click in Railway/GitHub,
or a confirmation signature.

Status as of 2026-09-07:

| Item | Status |
|---|---|
| GitHub repository private | Done (`chhaviiiii/CPP` is private) |
| GitHub Dependabot / vulnerability alerts | Enabled on the repo |
| GitHub admin today | Only `chhaviiiii` (Work Learn developer) |
| Branch protection on `main` | Not on yet — turn on after a UBC co-owner exists |
| Local Qualtrics CSVs on this workstation | Removed from the project tree (see Q13 below) |

---

## 1. Service ownership agreement (Q1)

Print or paste into an email. Fill the blanks. Both people sign. Attach to the PIA.

**Service:** CourseInsights (CPP course-evaluation report generator)

**Business owner (UBC employee):** ___________________________  Role: ____________

**Technical operator (Faculty/Dept IT or designated staff):** ___________________________

**Privacy liaison:** ___________________________  (Faculty ISO / Privacy Matters)

**Interim developer until handover date:** Chhavi Nayyar (Work Learn)

**Handover date:** _______________

The business owner is accountable for: access approvals, password rotation each
term, annual PIA review, and deciding who may upload Qualtrics exports.

The technical operator is accountable for: Railway and GitHub administration,
dependency/security updates (monthly), outage response, and `APP_PASSWORD` /
`SECRET_KEY` in Railway.

Until this is signed, CourseInsights remains a **limited-use pilot**, not a
production UBC service.

Signatures: Business owner ________  Date ______    Technical operator ________  Date ______

---

## 2. GitHub and Railway handover (Q21)

Do these in order. Do not skip MFA.

**GitHub**

1. Create or use a UBC-managed GitHub org/account (not a student personal account).
2. Invite that account as **Owner**. Confirm they can see the private repo.
3. Enable MFA on every account with access.
4. Settings → Branches → Add rule on `main`:
   - Require a pull request before merging
   - Require 1 approval
   - Do not allow force pushes
5. Settings → Secrets and variables: confirm no `APP_PASSWORD` is stored as a
   GitHub secret (it belongs in Railway only).
6. Remove `chhaviiiii` as admin after handover, or leave as a collaborator until
   the Work Learn appointment ends.
7. Push `main` so `.github/workflows/security.yml` and `.github/dependabot.yml`
   actually run (they are in the working tree; they only scan after they are
   on GitHub).

**Railway**

1. Log in to [railway.app](https://railway.app) → project for CourseInsights.
2. Settings → Members: add the technical operator with admin.
3. Enable 2FA on every Railway account.
4. Variables: confirm `APP_PASSWORD` and `SECRET_KEY` are set. `SECRET_KEY` is
   now required or the app will not start.
5. Transfer project ownership to the UBC account.
6. After transfer, rotate both `APP_PASSWORD` and `SECRET_KEY`.

---

## 3. Confirm volumes and password holders (Q3, Q5)

Email this to the program manager; keep their reply with the PIA.

> Please confirm:
>
> 1. CourseInsights will process about **2–4 Qualtrics CSV files per year**
>    and about **1,000–5,000 survey responses per year**. Correct / adjust: ____
> 2. Named staff who currently hold the shared application password
>    (CWL username + role). Estimate was 2–5 people:
>
>    | CWL | Name | Role |
>    |-----|------|------|
>    |     |      |      |
>
> 3. Password will be rotated each academic term and immediately when someone
>    on that list leaves. Agreed: Yes / No

---

## 4. Confirm the n < 5 rule (Q8)

Already implemented in code (`MIN_RESPONSE_THRESHOLD=5`).

Program / Privacy Matters only need to say in writing:

> We accept that instructor/section reports with fewer than 5 responses will
> omit free-text comments and demographic breakdowns, and that comments above
> that threshold are reproduced after redacting emails, phone numbers, and
> 8-digit identifiers. Residual re-identification risk remains; reports are
> Confidential and distributed only to the relevant instructor and program staff.

---

## 5. Local copies of real survey data (Q13)

Real Qualtrics exports were found under `data/` and related extract files on
the developer workstation. Those project copies were removed on 2026-09-07.

**Still do on the laptop (developer):**

```bash
# Empty Trash
# Check Downloads, Desktop, and Qualtrics export folders
# If Time Machine / iCloud / OneDrive / Google Drive had copies, delete there too
```

Confirm in writing: “No Qualtrics course-evaluation exports remain on the
developer workstation or personal cloud after handover.”

---

## 6. Railway region, logs, SOC 2, DPA (Q11, Q16, Q17)

Open the Railway project and write the values into the table. Then request
the vendor documents.

| Fact | Where to look | Write the answer |
|---|---|---|
| Service region | Service → Settings → Region | US West / US East / EU West / SE Asia (there is **no Canada region**) |
| Plan | Workspace billing | Hobby (7-day logs) or Pro (30-day logs) |
| HTTP / application log retention | [Railway logs docs](https://docs.railway.com/observability/logs) | Hobby 7 days; Pro 30 days; Enterprise up to 90 days |
| Workspace audit-log retention | [Audit logs](https://docs.railway.com/enterprise/audit-logs) | Hobby 48 hours; Pro 30 days; Enterprise 18 months |

**Documents (program manager or technical operator, UBC email):**

1. Trust Center: [https://trust.railway.com](https://trust.railway.com)
   - Request **SOC 2 Type II** (NDA/login).
   - Download **subprocessor list**.
2. Sign the DPA: [https://railway.com/legal/dpa](https://railway.com/legal/dpa)
   (self-serve). Attach the signed copy to the PIA.
3. Privacy policy: [https://railway.com/legal/privacy](https://railway.com/legal/privacy)

Paste this into the Trust Center request:

> UBC Continuing and Professional Programs is completing a Privacy Impact
> Assessment for CourseInsights, a staff-only tool that processes course
> evaluation CSVs in ephemeral containers (no database). Please provide the
> current SOC 2 Type II report, subprocessor list, and confirm where platform
> logs are stored.

---

## 7. Out-of-Canada risk note (Q16) — attach as-is, fill region

BC FIPPA (Bill 22) no longer requires storage only in Canada. A PIA and a
risk-benefit analysis are still required for sensitive personal information
processed outside Canada.

**Proposed classification (U1):** High Risk personal information (student
comments, instructor-identifiable evaluation results). Not Very High Risk
(no SIN, health, banking, or passwords in the Qualtrics payload as used here).

**Proposed service classification (U1):** Medium Risk Electronic Service —
limited staff user group, small annual volume, short data lifetime; a
confidentiality incident would affect one program cohort, not the University
as a whole.

**Foreign processing:** Railway Metal regions are California, Virginia,
Amsterdam, and Singapore only. Recorded region for this service: ________.

**Benefit:** The program can produce instructor/section reports each term
without storing a lasting copy of evaluation data on UBC or student devices.

**Risk and treatments:**

- Data is on Railway only for minutes (upload → process → download → delete).
- No volume, database, or backup.
- HTTPS in transit; no application-level encryption at rest during the
  processing window (Railway staff could theoretically access a live
  container). Residual risk accepted because lifetime is short and a DPA
  is in place.
- If Privacy Matters does not accept US/EU ephemeral processing, the
  technical operator will move the app to UBC-managed hosting
  (UBC Cloud / Azure Canada) before production sign-off.

Signed: Business owner ________  Date ______

---

## 8. UBC Information Security Standards mapping (Q14)

Formal sign-off still belongs to the Faculty ISO. This is the mapping they
review.

| Standard | How CourseInsights meets it | Gap |
|---|---|---|
| **U1 Classification** | Treat Qualtrics exports and PDFs as **High Risk** PI. Service: **Medium Risk**. | Owner must record this in the unit inventory. |
| **U2 Passwords** | Shared secret in Railway env only; constant-time compare; 5 tries / 15 min; rotate each term. Operator CWL typed at login. | Not individual CWL passwords. CWL SSO is the production target. |
| **U3 Transmission** | HTTPS + HSTS only. No email of CSVs through the app. Staff should not email unencrypted exports. | Staff procedure: use the app, do not mail CSVs. |
| **U4 Incidents** | Report to [soc@ubc.ca](mailto:soc@ubc.ca) / UBC Cybersecurity and the business owner. Preserve Railway logs (7 or 30 days). | Owner names an incident contact. |
| **U5 Encryption** | TLS in transit. No persistent store, so no at-rest database to encrypt. Secrets in Railway env. | No app-level encryption of `/tmp` during processing. |
| **U6 Remote work** | Staff use the HTTPS site from UBC or VPN as per unit policy. | Unit policy, not the app. |
| **U7 Devices** | Developer/operator laptops must be disk-encrypted (FileVault). No CSVs retained locally. | Confirm FileVault on handover machines. |
| **U8 Destruction** | CSV deleted after processing; PDFs deleted after download; 1-hour sweep; container disk is ephemeral. | Confirmed in code. |
| **U9 Service providers** | Only Railway. DPA + SOC 2 + subprocessors to be attached. | Complete Trust Center / DPA steps in §6. |
| **U12 Restricted software** | Not on UBC’s restricted list; PIA in progress. | PIA completion. |

Policy **SC14** is the parent policy. Course-evaluation data with comments is
personal information under FIPPA.

---

## 9. Emails to send

### A. UBC Cybersecurity review (Q19)

To: request via the [UBC Self-Service Portal](https://privacymatters.ubc.ca/pia-stra/pia-process-overview)
(Cybersecurity consult) or the contact given by Privacy Matters.

> Subject: CourseInsights (CPP) — request for application security review
>
> CourseInsights is a staff-only Flask app that turns Qualtrics course-evaluation
> CSVs into PDF reports. It does not keep a database. Hosting is Railway
> (ephemeral). We have completed a code-level review (auth, sessions, logging,
> retention, CSP, rate limiting, small-n suppression). Please review prior to
> production. PIA responses and ISS mapping attached.

### B. CWL / SSO (Q4) — production only

To: UBC Identity & Access / Authentication Services (via IST, sponsored by
the business owner — a student cannot register an SP).

> Subject: Request CWL (SAML/OIDC) for CourseInsights
>
> We currently use a shared password plus a typed CWL identifier as an interim
> control. For production we want CWL SSO so access is individual and can be
> deprovisioned with the employee lifecycle. Business owner: ________.
> App URL: ________. User group: CPP program staff only (estimated 2–5).

### C. Privacy Matters / PIA package

Attach: `PIA_Security_Responses.md`, this file (signed sections), Railway DPA,
SOC 2 (when received), architecture diagram (in the PIA), ISS mapping above.

---

## 10. What the student developer can finish vs what only UBC staff can do

| Can do now (developer / this repo) | Needs UBC employee |
|---|---|
| Keep the app’s technical controls working | Sign the ownership agreement |
| Push security workflow to GitHub after they approve a commit | Transfer GitHub org + Railway project |
| Delete leftover CSVs on this laptop | Confirm volumes and named password holders |
| Draft ISS mapping and risk note (done here) | Faculty ISO accepts the mapping |
| | Sign Railway DPA with UBC identity |
| | Request SOC 2 from Trust Center |
| | Request Cybersecurity review and CWL |
| | Decide: stay on Railway (out of Canada) or move to UBC Cloud |

CWL SSO is **not** required to close the questionnaire. It is the right
production authentication once IST sponsors it. The interim control (shared
password + typed CWL + audit log) is what is in the app today.
