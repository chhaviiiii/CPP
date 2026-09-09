# CourseInsights

A professional course analytics platform that generates individual PDF reports for each course with descriptive filenames and comprehensive analysis. Available as both a command-line tool and a user-friendly web interface.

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

### Option 1: Web Interface (Recommended)

#### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

#### 2. Start Web Server
```bash
python3 run_web.py
```

#### 3. Open Browser
Go to: http://localhost:3000

### Option 2: Command Line

#### 1. Install Dependencies
```bash
pip install -r requirements.txt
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
├── requirements.txt                # Python dependencies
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
Uses the default CSV file in the `data/` directory with facilitator separation.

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
- **Additional Comments**: Student feedback (formatted as bullet points)
- **Testimonial Information**: Students willing to provide testimonials
- **Student Demographics**: Background information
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

Required environment variables (Railway or Fly.io):

- `APP_PASSWORD` — shared access password
- `SECRET_KEY` — Flask session signing key (required in production; the app will not start without it)

Optional:

- `MAX_FILE_AGE_SECONDS` — orphaned report cleanup window (default `3600`)
- `MIN_RESPONSE_THRESHOLD` — suppress comments/demographics below this response count (default `5`)

**Canada hosting (Fly.io Toronto):** from a local Terminal run `./deploy_canada.sh`. That creates the app in region `yyz` (Toronto), sets secrets, and deploys. Confirm `fly status` shows region `yyz`.

Staff sign in with their UBC CWL / staff identifier plus the shared password. Uploaded CSVs are deleted immediately after processing. Generated reports are deleted after download.


