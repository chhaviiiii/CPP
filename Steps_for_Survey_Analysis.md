# Steps for Survey Analysis

## Step 1: Download Survey Data from Qualtrics

Go to Qualtrics: https://ubc.ca1.qualtrics.com (or your Qualtrics URL)

Click **Sign In** and login with your credentials.


## Step 2: Access Your Survey

Once logged in, find and click on the survey you want to analyze from your **Dashboard** or **Projects** list.


## Step 3: Export Survey Data

Click on the **Data & Analysis** tab at the top of the survey page.


## Step 4: Download CSV File

Click **Export & Import** button (usually on the right side of the Data & Analysis page).

Select **Export Data**.

Choose **CSV** as the file format.

**Important:** Select **Export Labels** (not "Export Values").

The system requires text labels like "Strongly Agree", "Agree", "Very useful" rather than numeric values like "1", "2", "5".

Click **Download**.

The CSV file will be saved to your computer (typically in your Downloads folder).


## Step 5: Open the Survey Analysis Web Interface

Open your web browser and go to: **https://cpp.fly.dev**

This is the current CourseInsights site. The earlier Railway link
(`https://cpp-production-7774.up.railway.app/`) is no longer in service and
cannot redirect; use the Fly.io address above.

*(Note: If you're running a local version for development, you can access it at http://localhost:3000 after starting the server with `python3 run_web.py`)*


## Step 6: Upload Your CSV File

On the web interface, click **Choose File** or **Browse** button.

Navigate to your Downloads folder (or wherever you saved the CSV file).

Select the downloaded CSV file from Qualtrics.

Choose your analysis type:
- **Course Instructor & Section Analysis** - Separate reports for each course that each facilitator teaches, with descriptive filenames including course numbers, sections, codes, and dates
- **Course Number Analysis** - Separate reports grouped by course number, with enhanced executive summary including key strengths and areas for improvement


## Step 7: Start Analysis

Click **Upload and Analyze** button.

Wait for the analysis to complete. You will see a progress indicator while the system processes your data.


## Step 8: Download Your Reports

Once analysis is complete, you will see a list of generated PDF reports.

You can:
- Click **Download** next to individual reports to download them one at a time
- Click **Download All** to download all reports as a ZIP file

Each report will be saved to your computer with a descriptive filename that includes:
- Facilitator name (or course information)
- Course number and section
- Date information


## Step 9: Review Your Reports

Open the downloaded PDF files to review:
- Executive Summary
- Facilitator Performance Analysis
- Course Evaluation Analysis
- Course Components Analysis
- Student Demographics
- Student Comments and Feedback


## Alternative: Command Line Analysis

If you prefer using the command line instead of the web interface:

1. Open Terminal (Mac) or Command Prompt (Windows)

2. Navigate to the project folder:
   ```bash
   cd /Users/chhavinayyar/CPP
   ```

3. Run the analysis:
   ```bash
   python3 run_analysis.py data/your_survey_file.csv
   ```

4. Find your reports in the `analysis_pdf_reports/` folder


## Need Help or Encountering Errors?

If you encounter any errors or have questions while using the survey analysis tool, please email:

**chhavi.nayyar@ubc.ca**

Include details about:
- What step you were on when the error occurred
- The error message (if any)
- The file you were trying to upload
- Screenshots if possible
