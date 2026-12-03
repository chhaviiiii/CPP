#!/usr/bin/env python3
"""
Generate the CourseInsights sample package from fully synthetic data.

Everything produced here is fictional: instructor names are placeholders
("Sample Instructor A"), comments are written for this script, and the only
contact details are reserved example values (example.com, 555 numbers) that
exist to demonstrate redaction.

Outputs (relative to this folder):
    sample_qualtrics_export.csv          Qualtrics-style label export (3 header rows)
    reports/instructor/*.pdf              "Instructor section reports" output
    reports/course_section/*.pdf          "Course section analysis" output

Run from the repository root:
    python3 samples/generate_samples.py
"""

import csv
import os
import random
import shutil
import sys
import tempfile
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, 'courseinsights'))

from csv_intake import normalize_upload  # noqa: E402
from survey_analyzer import SurveyAnalysisPDFSystem  # noqa: E402
from comprehensive_course_section_analysis import ComprehensiveCourseSectionAnalysis  # noqa: E402

SEED = 20261202
CSV_PATH = os.path.join(HERE, 'sample_qualtrics_export.csv')
REPORTS_DIR = os.path.join(HERE, 'reports')

LIKERT = ['Strongly Agree', 'Agree', 'Neutral', 'Disagree', 'Strongly Disagree']
USEFUL = ['Very useful', 'Somewhat useful', 'Neutral', 'Not very useful', 'Not useful at all']
INTEREST = ['Very interested', 'Somewhat interested', 'Neutral', 'Not very interested', 'Not interested at all']
HELPFUL = ['Very helpful', 'Somewhat helpful', 'Neutral', 'Not very helpful', 'Not helpful at all']
DIFFICULTY = ['Too easy', 'The right level', 'Too difficult']
EMPLOYMENT = ['Working full-time', 'Working part-time', 'Self-employed', 'Unemployed']
EXPERIENCE = ['Less than 1 year', '1-2 years', '3-5 years', '5-9 years', '10-14 years', '15+ years']
EDUCATION = ['Diploma or Certificate', 'Associate  and/or Bachelor Degree',
             'Applied Master Degree', 'Research-based Master Degree', 'PhD']
MOTIVATIONS = ['Career advancement', 'Career change', 'Personal interest', 'Required by employer']
JOBS = ['Analyst, public sector', 'Software developer, technology', 'Project coordinator, healthcare',
        'Teacher, education', 'Consultant, professional services', 'Researcher, academia']

# Each section: course, instructor, response count, and a quality profile
# (weights over the 5-point scales, best first). Section 0104-001 is
# deliberately below the 5-response privacy threshold.
SECTIONS = [
    dict(course='0101', title='Programming in Python for Data Science', section='0101-001',
         instructor='Sample Instructor A', n=18, profile=[45, 38, 10, 5, 2]),
    dict(course='0101', title='Programming in Python for Data Science', section='0101-002',
         instructor='Sample Instructor B', n=12, profile=[25, 40, 20, 10, 5]),
    dict(course='0102', title='Data Visualization', section='0102-001',
         instructor='Sample Instructor A', n=9, profile=[50, 35, 10, 5, 0]),
    dict(course='0103', title='Introduction to Machine Learning', section='0103-001',
         instructor='Sample Instructor C', n=14, profile=[15, 35, 25, 17, 8]),
    dict(course='0104', title='Cloud Computing Fundamentals', section='0104-001',
         instructor='Sample Instructor B', n=3, profile=[30, 40, 20, 10, 0]),
]

POSITIVE = [
    'Clear explanations and well-paced modules.',
    'The weekly labs made the concepts stick.',
    'Feedback on assignments was detailed and timely.',
    'Great real-world examples that I could use at work right away.',
    'Office hours were very helpful when I got stuck.',
    'Loved the hands-on projects.',
]
CONSTRUCTIVE = [
    'Some videos were long; shorter segments would help.',
    'More worked examples before the assignments would be useful.',
    'The workload in week 4 was much heavier than other weeks.',
    'Would appreciate clearer rubrics for the final project.',
    'A few quiz questions did not match the lecture content.',
]
# Comments that contain contact details, to demonstrate automatic redaction.
REDACTION_DEMOS = [
    'Happy to chat more, reach me at alex.sample@example.com.',
    'Please call me at 604-555-0142 about the next course.',
]


def weighted(rng, options, weights):
    return rng.choices(options, weights=weights[:len(options)], k=1)[0]


def build_rows(rng):
    fields = [
        'StartDate', 'EndDate', 'Status', 'Progress', 'Duration (in seconds)', 'Finished',
        'RecordedDate', 'ResponseId', 'DistributionChannel', 'UserLanguage',
        'Q1',
        *[f'Q2_{i}' for i in range(1, 8)], 'Q3',
        *[f'Q4_{i}' for i in range(1, 8)], 'Q5',
        *[f'Q6_{i}' for i in range(1, 6)],
        'Q7_1', 'Q8_1', 'Q9', 'Q10', 'Q11', 'Q12', 'Q13', 'Q14', 'Q15',
        'Q17', 'Q18', 'Q19', 'Q20', 'Q21', 'Q22', 'Q24',
        'CourseTitle', 'CourseNumber', 'CourseSectionNumber',
    ]
    question_text = {
        'StartDate': 'Start Date', 'EndDate': 'End Date', 'Status': 'Response Type',
        'Progress': 'Progress', 'Duration (in seconds)': 'Duration (in seconds)',
        'Finished': 'Finished', 'RecordedDate': 'Recorded Date', 'ResponseId': 'Response ID',
        'DistributionChannel': 'Distribution Channel', 'UserLanguage': 'User Language',
        'Q1': 'Course Facilitator',
        'Q2_1': 'The facilitator explained course requirements and learning expectations',
        'Q2_2': 'The facilitator motivated my learning',
        'Q2_3': 'The facilitator facilitated better comprehension',
        'Q2_4': 'The facilitator provided useful feedback on my learning progress',
        'Q2_5': 'The facilitator showed interest in supporting my learning',
        'Q2_6': 'The facilitator supported my learning journey well',
        'Q2_7': 'Overall, I learned a great deal from the facilitator',
        'Q3': 'Additional comments about the facilitator',
        'Q4_1': 'Course content clearly defined expectations',
        'Q4_2': 'The course description accurately reflected the content',
        'Q4_3': 'Content was presented and organized well',
        'Q4_4': 'Course materials increased my knowledge and skills',
        'Q4_5': 'Assignments facilitated my learning',
        'Q4_6': 'Overall, I was satisfied with the course experience',
        'Q4_7': 'I would recommend this course to others',
        'Q5': 'Additional comments about the course',
        'Q6_1': 'How useful were: Lecture videos with slides',
        'Q6_2': 'How useful were: Self-paced slides with transcript',
        'Q6_3': 'How useful were: Lecture video transcripts',
        'Q6_4': 'How useful were: Interactive coding and multiple choice',
        'Q6_5': 'How useful were: Assignments',
        'Q7_1': 'Hours per week spent on the course',
        'Q8_1': 'Times attended office hours',
        'Q9': 'How interested were you in attending office hours?',
        'Q10': 'How helpful were office hours?',
        'Q11': 'How would you rate the course difficulty?',
        'Q12': 'What were the strengths of this course?',
        'Q13': 'Suggestions for course improvement',
        'Q14': 'Suggestions for facilitator improvement',
        'Q15': 'How will you apply what you learned?',
        'Q17': 'What is your current employment status?',
        'Q18': 'Job title and industry',
        'Q19': 'Years of work experience',
        'Q20': 'Motivations for completing the course',
        'Q21': 'Highest level of education',
        'Q22': 'Previous UBC affiliation',
        'Q24': 'Would you be open to providing a testimonial?',
        'CourseTitle': 'CourseTitle', 'CourseNumber': 'CourseNumber',
        'CourseSectionNumber': 'CourseSectionNumber',
    }
    import_ids = {f: '{"ImportId":"%s"}' % f for f in fields}

    rows = []
    response_no = 0
    base = datetime(2026, 4, 20, 9, 0, 0)
    for sec in SECTIONS:
        profile = sec['profile']
        for i in range(sec['n']):
            response_no += 1
            start = base + timedelta(hours=7 * response_no, minutes=rng.randint(0, 59))
            duration = rng.randint(240, 900)
            end = start + timedelta(seconds=duration)
            row = {
                'StartDate': start.strftime('%Y-%m-%d %H:%M:%S'),
                'EndDate': end.strftime('%Y-%m-%d %H:%M:%S'),
                'Status': 'IP Address', 'Progress': '100', 'Duration (in seconds)': str(duration),
                'Finished': 'True', 'RecordedDate': end.strftime('%Y-%m-%d %H:%M:%S'),
                'ResponseId': f'R_SAMPLE{response_no:04d}', 'DistributionChannel': 'anonymous',
                'UserLanguage': 'EN', 'Q1': sec['instructor'],
                'CourseTitle': sec['title'], 'CourseNumber': sec['course'],
                'CourseSectionNumber': sec['section'],
            }
            for q in [f'Q2_{k}' for k in range(1, 8)] + [f'Q4_{k}' for k in range(1, 8)]:
                row[q] = weighted(rng, LIKERT, profile)
            for q in [f'Q6_{k}' for k in range(1, 6)]:
                row[q] = weighted(rng, USEFUL, profile)
            row['Q7_1'] = str(rng.randint(3, 12))
            row['Q8_1'] = str(rng.randint(0, 5))
            row['Q9'] = weighted(rng, INTEREST, profile)
            row['Q10'] = weighted(rng, HELPFUL, profile)
            row['Q11'] = weighted(rng, DIFFICULTY, [15, 70, 15])

            good = profile[0] + profile[1] >= 60
            row['Q3'] = rng.choice(POSITIVE if good else CONSTRUCTIVE) if rng.random() < 0.6 else ''
            row['Q5'] = rng.choice(POSITIVE + CONSTRUCTIVE) if rng.random() < 0.5 else ''
            row['Q12'] = rng.choice(POSITIVE) if rng.random() < 0.6 else ''
            row['Q13'] = rng.choice(CONSTRUCTIVE) if rng.random() < 0.5 else ''
            row['Q14'] = rng.choice(CONSTRUCTIVE) if rng.random() < 0.3 else ''
            row['Q15'] = rng.choice([
                'Automating reporting tasks at work.', 'Building dashboards for my team.',
                'Preparing for a career change into data roles.', 'Applying it to a research project.',
            ]) if rng.random() < 0.5 else ''
            # Two responses carry contact details to show redaction in the reports.
            if response_no in (2, 7):
                row['Q5'] = REDACTION_DEMOS[0 if response_no == 2 else 1]

            row['Q17'] = rng.choice(EMPLOYMENT)
            row['Q18'] = rng.choice(JOBS)
            row['Q19'] = rng.choice(EXPERIENCE)
            row['Q20'] = ','.join(rng.sample(MOTIVATIONS, k=rng.randint(1, 2)))
            row['Q21'] = rng.choice(EDUCATION)
            row['Q22'] = rng.choice(['Yes', 'No', 'No'])
            row['Q24'] = 'Yes' if rng.random() < 0.35 else 'No'
            rows.append(row)
    return fields, question_text, import_ids, rows


def write_csv(fields, question_text, import_ids, rows):
    with open(CSV_PATH, 'w', newline='', encoding='utf-8') as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerow(question_text)
        writer.writerow(import_ids)
        writer.writerows(rows)


def collect_pdfs(src, dest):
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    count = 0
    for root, _, files in os.walk(src):
        for name in sorted(files):
            if name.endswith('.pdf'):
                shutil.copy2(os.path.join(root, name), os.path.join(dest, name))
                count += 1
    return count


def main():
    # Seeded on purpose so the sample data is reproducible; not used for security.
    rng = random.Random(SEED)  # nosec B311
    write_csv(*build_rows(rng))

    with tempfile.TemporaryDirectory() as tmp:
        # Run the same intake step the website applies to every upload.
        upload = os.path.join(tmp, 'upload.csv')
        shutil.copyfile(CSV_PATH, upload)
        normalize_upload(upload)

        instructor = SurveyAnalysisPDFSystem(upload, 'facilitator')
        instructor.output_dir = os.path.join(tmp, 'instructor')
        instructor.generate_all_pdf_reports()

        section = ComprehensiveCourseSectionAnalysis([upload], filter_sections=None)
        section.base_output_dir = os.path.join(tmp, 'course_section')
        section.generate_all_section_reports()

        n_i = collect_pdfs(instructor.output_dir, os.path.join(REPORTS_DIR, 'instructor'))
        n_s = collect_pdfs(section.base_output_dir, os.path.join(REPORTS_DIR, 'course_section'))

    total = sum(s['n'] for s in SECTIONS)
    sys.stdout.write(
        f'Wrote {total} synthetic responses to {os.path.relpath(CSV_PATH, REPO)}\n'
        f'Generated {n_i} instructor reports and {n_s} course section reports in '
        f'{os.path.relpath(REPORTS_DIR, REPO)}/\n'
    )


if __name__ == '__main__':
    main()
