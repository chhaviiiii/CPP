# CourseInsights

A shared-password-gated course-evaluation reporting application intended for
authorized UBC staff. It converts Qualtrics CSV exports into instructor- and
section-level PDF reports. The supported production
deployment is `https://cpp.fly.dev` on one Fly.io Machine in Toronto (`yyz`).

> Real Qualtrics exports must be processed only through the approved production
> service. Local use is for synthetic test data only.

## Features

- **Smart Course Separation**: Automatically creates separate reports for each course each facilitator teaches
- **Descriptive Filenames**: Reports include course numbers, sections, codes, and dates for easy identification
- **Professional PDF Format**: Clean, minimalistic design with proper formatting
- **Comprehensive Analysis**: Includes all survey questions with proper response scales
- **Course-Specific Insights**: Tailored analysis for each individual course
- **Testimonial Information**: Shows students willing to provide testimonials
- **Demographics Analysis**: Student background information
- **Key Performance Indicators**: Summary metrics for each course
- **Web Interface**: User-friendly browser-based interface with smart analysis
- **File Upload**: Easy CSV file upload and processing

## Quick Start

### Local development with synthetic data

#### 1. Install Dependencies
```bash
pip install --require-hashes -r requirements.txt
```

#### 2. Set development-only credentials and start
```bash
export APP_PASSWORD='development-only-password'
export SECRET_KEY='development-only-secret'
export AUTHORIZED_OPERATORS='staff.user'
python3 app.py
```

#### 3. Open Browser
Go to: http://127.0.0.1:8080

## Output

The application generates PDF reports (per instructor or per course section),
available as individual downloads or a single ZIP. Reports are held only for the
retention window described below and are never written to a database.

## Run on your own computer (Docker)

Survey data never leaves the computer: the app is reachable only from this machine,
and uploads and reports are held in memory inside the container. There is no
sign-in in this mode; the computer's own login is the access control.

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and open it.
2. Start it once from a terminal in this folder:

   ```bash
   docker compose up -d --build
   ```

3. Open <http://127.0.0.1:8765>.

After the first start, use Docker Desktop's **Containers** list: the `courseinsights`
row has start/stop buttons and an `8765:8080` link that opens the app. Do not start
copies from **Images → Run**; they have no port and cannot be opened.

`LOCAL_MODE` is refused on any hosted (production) deployment, which always
requires the password and an approved operator.

## Samples

The [`samples/`](samples/) folder has a synthetic Qualtrics export and the PDFs both report types produce from it, including examples of small-group suppression and contact-detail redaction. See [samples/README.md](samples/README.md).

## Web Interface Features

- **Easy File Upload**: Drag and drop or click to upload CSV files
- **Real-time Processing**: See progress as your data is analyzed
- **Instant Downloads**: Download individual or all reports at once
- **Professional UI**: Clean, modern interface built with Bootstrap
- **Responsive Design**: Works on desktop, tablet, and mobile devices
- **Session Management**: Secure file handling with unique session IDs

## File Structure

```
├── app.py                                   # Flask web application
├── privacy_controls.py                      # Redaction and small-group suppression
├── survey_analyzer.py                       # Instructor report generation
├── comprehensive_course_section_analysis.py # Course section report generation
├── templates/                               # HTML templates
├── static/                                  # CSS, JavaScript, self-hosted vendor assets
├── tests/                                   # Security and privacy regression tests
├── pia/                                     # Privacy impact assessment package
├── Dockerfile, fly.toml                     # Production container and Fly.io config
├── requirements.in / requirements.txt       # Production dependencies (hash-locked)
├── requirements-ci.in / requirements-ci.txt # CI dependencies (hash-locked)
├── SECURITY.md                              # Incident handling
└── README.md
```

## Report Contents

Each group report includes:
- **Overview**: Total responses, course and section metadata, response rate
- **Facilitator Performance Analysis**: 7 Likert scale questions
- **Course Evaluation Analysis**: 7 Likert scale questions  
- **Course Component Analysis**: 5 usefulness rating questions
- **Additional Comments**: Redacted student feedback when the response count is at least five
- **Testimonial Information**: Students willing to provide testimonials
- **Student Demographics**: Background information when the response count is at least five
- **Key Performance Indicators**: Summary metrics

## Technical Details

- **Data Processing**: Uses pandas for efficient CSV handling
- **PDF Generation**: Uses ReportLab for professional PDF creation
- **Response Scales**: Properly handles Likert scales, usefulness ratings, and demographics
- **Text Formatting**: Automatically formats long comments as bullet points
- **Table Design**: Clean vertical tables with all response options shown

## Production configuration

Required Fly.io secrets:

- `APP_PASSWORD` — shared access password
- `SECRET_KEY` — Flask session signing key (required in production; the app will not start without it)
- `AUTHORIZED_OPERATORS` — comma-separated list of approved CWL/staff identifiers (case-insensitive; required in production, the app will not start without it). Maintain the actual list only as a Fly secret, never in git: `flyctl secrets set AUTHORIZED_OPERATORS='cwl1,cwl2,...' -a cpp`

Optional:

- `MAX_FILE_AGE_SECONDS` — orphaned report cleanup window (default `3600`)
- `MIN_RESPONSE_THRESHOLD` — may raise, but cannot lower, the privacy floor of `5`

The Fly configuration keeps one Machine running in `yyz` so the periodic
retention janitor can enforce the one-hour cleanup limit. Production runs as an
unprivileged container user and has no database, object store, Fly Volume, or
application backup.

Staff sign in with a typed UBC CWL/staff identifier plus the shared password.
Production also checks the identifier against the `AUTHORIZED_OPERATORS` Fly
secret. The identifier is an interim accountability field, not verified CWL SSO.
Uploaded CSVs are deleted immediately after processing. Generated reports are
deleted when a download response is prepared, on discard, or by the one-hour
periodic sweep.

## Security verification

```bash
python3 -m unittest discover -s tests -v
pip-audit -r requirements.txt
bandit -r app.py privacy_controls.py survey_analyzer.py comprehensive_course_section_analysis.py
```

When a direct production dependency changes, regenerate the lock with
`pip-compile --generate-hashes --strip-extras --allow-unsafe --output-file=requirements.txt requirements.in`.
Regenerate the CI lock from `requirements-ci.in` using the same options.
The GitHub workflow also builds the production image, emits an SPDX SBOM, and
fails on fixed high/critical container vulnerabilities.

See `SECURITY.md` for incident handling and
`pia/CourseInsights_PIA_Responses_2026-09-09.pdf` for the current PIA package.


