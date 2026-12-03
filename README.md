# CourseInsights

Turns Qualtrics course-evaluation exports into PDF reports, either one per
instructor or one per course section. It runs on your own computer with
Docker Desktop, so survey data never leaves the machine.

## Download

**[Download CourseInsights (ZIP)](https://github.com/chhaviiiii/CPP/archive/refs/heads/main.zip)**

This link always gives the newest version. To update, download it again,
unzip it and double-click the start file; your old folder can be deleted.

**Step-by-step guide, from the Qualtrics export to the PDF reports:**
[CourseInsights user guide](https://docs.google.com/document/d/1SY2hDNc3CgfiCZPx2YEfXAAD5_LMtxqBjMF1_XqrzK4/edit)

## Quick start

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and open it once.
2. Unzip the download (a folder called `CPP-main`).
3. Double-click **Start CourseInsights.command** (Mac) or **Start CourseInsights.bat** (Windows).
   The first start takes a few minutes. Your browser then opens
   <http://127.0.0.1:8765>.
4. Upload the Qualtrics CSV, choose a report type and download the PDFs.

To stop it, open Docker Desktop → **Containers** → **courseinsights** → **Stop**.
To start it again, press **Start** there or double-click the start file.

## What the reports include

- Instructor/facilitator ratings, course ratings and course-component usefulness
- Course difficulty, demographics and testimonial interest
- Student comments, with email addresses and phone numbers redacted
- A rule-based executive summary (no AI is used anywhere)

Comments and demographics are left out of any report with fewer than 5
responses. Responses with no instructor or course details go into reports
labelled **Unassigned**, and the results page says how many there were.

Both Qualtrics survey layouts (CompSci template and Cloud/AI/Cyber) are
supported. Exports may be CSV or TSV, including files re-saved in Excel.

## Privacy

- Nothing is stored: the uploaded file is deleted once reports are made, and the
  reports are deleted when downloaded (or after one hour).
- Qualtrics contact and location fields (names, email, IP address, GPS) are
  removed before analysis.
- The app is reachable only from the computer it runs on.

See [samples/](samples/) for a synthetic export and the reports it produces.

## Repository layout

```
courseinsights/   Application code, page templates and styles
samples/          Synthetic export and example reports
tests/            Automated tests
requirements/     Locked Python dependencies
deploy/           Hosted (Fly.io) deployment
Start CourseInsights.command / .bat   Double-click launchers
compose.yaml, Dockerfile              Docker Desktop setup
```

## For developers

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

Dependencies are hash-locked. After changing `requirements/requirements.in`,
regenerate the lock from the `requirements/` folder with
`pip-compile --generate-hashes --strip-extras --allow-unsafe --output-file=requirements.txt requirements.in`
(and the same for `requirements-ci.in`).

A hosted copy runs at `https://cpp.fly.dev` and requires a password and an
approved operator; deploy it with `deploy/deploy_canada.sh`. See
[SECURITY.md](SECURITY.md) for incident handling.
