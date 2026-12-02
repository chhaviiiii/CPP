# CourseInsights

A shared-password-gated course-evaluation reporting application intended for
authorized UBC staff. It converts Qualtrics CSV exports into instructor- and
section-level PDF reports. The supported production
deployment is `https://cpp.fly.dev` on one Fly.io Machine in Toronto (`yyz`).
Railway is disabled.

> Real Qualtrics exports must be processed only through the approved production
> service. Local and command-line use is for synthetic test data only.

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

### Command line (synthetic data only)

#### 1. Install Dependencies
```bash
pip install --require-hashes -r requirements.txt
```

#### 2. Run Analysis
```bash
python3 run_analysis.py
```

Or specify a custom CSV file:
```bash
python3 run_analysis.py data/survey_data.csv
```

## Output

The system generates:
- Individual PDF reports for each facilitator in `facilitator_pdf_reports/`
- Overall summary PDF report
- Professional formatting with tables and bullet points

## Web Interface Features

- **Easy File Upload**: Drag and drop or click to upload CSV files
- **Real-time Processing**: See progress as your data is analyzed
- **Instant Downloads**: Download individual or all reports at once
- **Professional UI**: Clean, modern interface built with Bootstrap
- **Responsive Design**: Works on desktop, tablet, and mobile devices
- **Session Management**: Secure file handling with unique session IDs

## File Structure

```
├── app.py                          # Flask web application
├── run_web.py                      # Web server startup script
├── start_web.sh                    # Easy startup script (Unix/Mac)
├── survey_analyzer.py              # Main analysis system
├── run_analysis.py                 # Command-line runner script
├── requirements.in                 # Direct production dependencies
├── requirements.txt                # Hash-locked transitive production dependencies
├── requirements-ci.in              # Test, audit, and PIA-rendering dependencies
├── requirements-ci.txt             # Hash-locked CI dependency environment
├── templates/                      # HTML templates
│   ├── base.html
│   ├── index.html
│   └── results.html
├── static/                         # CSS and JavaScript
│   ├── css/style.css
│   └── js/main.js
├── data/                           # CSV data files
├── facilitator_pdf_reports/        # Generated PDF reports
├── uploads/                        # Temporary upload storage
├── results/                        # Session-based results
└── README.md                       # This documentation
```

## Usage Examples

### Default Usage
```bash
python3 run_analysis.py
```
Use only generated/synthetic CSVs. Do not place real survey exports in the
repository or project `data/` directory.

### Custom CSV File and Separation Method
```bash
python3 run_analysis.py /path/to/your/survey_data.csv facilitator
python3 run_analysis.py /path/to/your/survey_data.csv course_title
python3 run_analysis.py /path/to/your/survey_data.csv course_code
```

**Separation Methods:**
- `facilitator` - Separate reports by instructor/facilitator (default)
- `course_title` - Separate reports by course title
- `course_code` - Separate reports by full course code

## Report Contents

Each group report includes:
- **Overview**: Total responses, relevant metadata based on separation method, response rate
- **Facilitator Performance Analysis**: 7 Likert scale questions
- **Course Evaluation Analysis**: 7 Likert scale questions  
- **Course Component Analysis**: 5 usefulness rating questions
- **Additional Comments**: Redacted student feedback when the response count is at least five
- **Testimonial Information**: Students willing to provide testimonials
- **Student Demographics**: Background information when the response count is at least five
- **Key Performance Indicators**: Summary metrics

**Separation Method Details:**
- **By Facilitator**: Shows courses taught, course numbers, section numbers
- **By Course Title**: Shows instructors, course codes
- **By Course Code**: Shows course titles, instructors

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


