#!/usr/bin/env python3
"""
Automated Survey Analysis System - PDF Version
Generates professional PDF reports for each course facilitator
"""

from html import escape as _html_escape

import pandas as pd
import numpy as np
from collections import Counter
import os
import re
from datetime import datetime
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from csv_intake import count_answers, single_options
from privacy_controls import (
    apply_disclosure_controls,
    below_threshold,
    disclosure_suppression_notice,
    suppression_notice,
    sanitize_comment,
    scrub_direct_identifiers,
)

# Keep course/section identifiers as text so leading zeros ("0101") survive.
ID_COLUMNS_AS_TEXT = {name: str for name in (
    'CourseNumber', 'CourseSectionNumber', 'SectionNumber', 'CourseCode', 'Full Course Code')}


def xml_escape(text):
    """Escape &, < and > for ReportLab paragraph markup."""
    return _html_escape(text, quote=False)


def _join_labels(values):
    """Join report labels for ReportLab markup: coerce to text and escape &, <, >."""
    return ', '.join(xml_escape(str(v)) for v in values if str(v).strip())


def _progress(*args, **kwargs):
    """Intentionally a no-op: report content (e.g. instructor names, file
    names) must never be written to stdout or application logs."""
    return None


class SurveyAnalysisPDFSystem:
    def __init__(self, csv_file_path, separation_method='facilitator'):
        """Initialize the system with CSV file path and separation method"""
        self.csv_file_path = csv_file_path
        self.separation_method = separation_method  # 'facilitator', 'course_title', 'course_code'
        self.df = None
        self.groups = []  # Will contain facilitators, course titles, or course codes
        self.questions = self.get_question_mapping()
        self.output_dir = "analysis_pdf_reports"
        
        # PDF styles
        self.styles = getSampleStyleSheet()
        self.setup_custom_styles()
        
    def setup_custom_styles(self):
        """Setup custom styles for PDF generation"""
        # Title style - minimalistic
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=16,
            spaceAfter=20,
            alignment=TA_CENTER,
            textColor=colors.black
        ))
        
        # Heading style - minimalistic
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading1'],
            fontSize=12,
            spaceAfter=10,
            spaceBefore=15,
            textColor=colors.black,
            borderWidth=0
        ))
        
        # Subheading style - minimalistic
        self.styles.add(ParagraphStyle(
            name='CustomSubHeading',
            parent=self.styles['Heading2'],
            fontSize=11,
            spaceAfter=6,
            spaceBefore=8,
            textColor=colors.grey
        ))
        
        # Body text style
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceAfter=4,
            alignment=TA_LEFT
        ))
        
        # Bullet point style
        self.styles.add(ParagraphStyle(
            name='BulletPoint',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceAfter=3,
            leftIndent=20,
            bulletIndent=10,
            bulletText='•'
        ))
        
        # Metric style for key numbers
        self.styles.add(ParagraphStyle(
            name='Metric',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceAfter=3,
            leftIndent=15,
            textColor=colors.darkgrey
        ))
        
    def get_question_mapping(self):
        """Map question codes to readable descriptions"""
        return {
            'Q1': 'Course Facilitator',
            'Q2_1': 'Explained course requirements and learning expectations',
            'Q2_2': 'Motivated learning',
            'Q2_3': 'Facilitated better comprehension',
            'Q2_4': 'Provided useful feedback on learning progress',
            'Q2_5': 'Showed interest in supporting learning',
            'Q2_6': 'Supported learning journey well',
            'Q2_7': 'Overall, learned a great deal from facilitator',
            'Q3': 'Additional comments about facilitator',
            'Q4_1': 'Course content clearly defined expectations',
            'Q4_2': 'Course description accurately reflected content',
            'Q4_3': 'Content presented and organized well',
            'Q4_4': 'Course materials increased knowledge and skills',
            'Q4_5': 'Assignments facilitated learning',
            'Q4_6': 'Overall satisfied with course experience',
            'Q4_7': 'Would recommend this course to others',
            'Q5': 'Additional comments about course',
            'Q6_1': 'Usefulness: Lecture videos with slides',
            'Q6_2': 'Usefulness: Self-paced slides with transcript',
            'Q6_3': 'Usefulness: Lecture video transcripts',
            'Q6_4': 'Usefulness: Interactive coding and multiple choice',
            'Q6_5': 'Usefulness: Assignments',
            'Q7_1': 'Hours per week spent on course',
            'Q8_1': 'Times attended office hours',
            'Q9': 'Interest in attending office hours',
            'Q10': 'Helpfulness of office hours',
            'Q11': 'Course difficulty level',
            'Q12': 'Course strengths',
            'Q13': 'Suggestions for course improvement',
            'Q14': 'Suggestions for facilitator improvement',
            'Q15': 'Application of learned skills',
            'Q17': 'Current employment status',
            'Q18': 'Job title and industry',
            'Q19': 'Years of work experience',
            'Q20': 'Motivations for completing course',
            'Q21': 'Highest level of education',
            'Q22': 'Previous UBC affiliation',
            'Q24': 'Open to providing testimonial',
            'CourseTitle': 'Course Title',
            'Instructor': 'Instructor'
        }
    
    def load_and_clean_data(self):
        """Load the CSV file and clean the data"""
        _progress("🔄 Loading and cleaning data...")
        
        # Read the CSV file
        self.df = pd.read_csv(self.csv_file_path, dtype=ID_COLUMNS_AS_TEXT)
        
        # Auto-detect and clean CSV format
        self.detect_and_clean_csv_format()
        self.remap_standard_layout()
        
        # Handle different CSV structures
        self.standardize_columns()
        if 'ResponseId' in self.df.columns:
            response_ids = self.df['ResponseId']
            keep = response_ids.isna() | ~response_ids.duplicated(keep='first')
            self.df = self.df[keep].reset_index(drop=True)
        self.df = scrub_direct_identifiers(self.df)

        _progress(f"✅ Loaded {len(self.df)} survey responses")
        return self.df
    
    # The Cloud/AI/Cyber survey numbers its questions differently from the
    # CompSci template this report was built around. Map each question to the
    # template question with the same meaning, and use the survey's own wording.
    STANDARD_LAYOUT_MAP = {
        **{f'Q1_{i}': f'Q2_{i}' for i in range(1, 7)},   # instructor statements
        'Q2': 'Q3',                                        # comments about instructor
        **{f'Q3_{i}': f'Q4_{i}' for i in range(1, 8)},   # course statements
        **{f'Q4_{i}': f'Q6_{i}' for i in range(1, 7)},   # component usefulness
        'Q5': 'Q11',    # course difficulty
        'Q7': 'Q12',    # most helpful parts
        'Q8': 'Q13',    # parts that could be improved
        'Q16': 'Q5',    # additional comments about the course
        'Q12': 'Q17',   # employment status
        'Q14': 'Q21',   # education
        'Q15': 'Q22',   # previous UBC affiliation
        'Q17': 'Q24',   # testimonial
    }
    STANDARD_LAYOUT_LABELS = {
        'Q2_1': 'Made it clear what students were expected to learn',
        'Q2_2': 'Communicated the subject matter effectively',
        'Q2_3': 'Helped inspire interest in learning the subject matter',
        'Q2_4': 'Evaluation of student learning was fair',
        'Q2_5': 'Showed concern for student learning',
        'Q2_6': 'Overall, the instructor was effective',
        'Q3': 'Additional comments about the instructor',
        'Q4_1': 'Course description accurately reflected content',
        'Q4_2': 'Online course modules were easy to follow',
        'Q4_3': 'Course content applicable to career or personal goals',
        'Q4_4': 'Course materials increased knowledge and skills',
        'Q4_5': 'Course was the right level of difficulty',
        'Q4_6': 'Course pace was appropriate',
        'Q4_7': 'Overall, satisfied with the course',
        'Q5': 'Additional feedback about the course',
        'Q6_1': 'Usefulness: Lectures and presentations',
        'Q6_2': 'Usefulness: Hands-on exercises and labs',
        'Q6_3': 'Usefulness: Reading materials and resources',
        'Q6_4': 'Usefulness: Assignments and projects',
        'Q6_5': 'Usefulness: Discussions and interactions',
        'Q6_6': 'Usefulness: Overall course components',
        'Q12': 'Most helpful parts of the course',
        'Q13': 'Parts of the course that could be improved',
    }

    def remap_standard_layout(self):
        """Translate Cloud/AI/Cyber-layout columns to this report's question codes."""
        columns = set(self.df.columns)
        if not ({'Q1_1', 'Q3_1'} <= columns) or 'Q2_1' in columns:
            return
        renames = {}
        for col in self.df.columns:
            if col in self.STANDARD_LAYOUT_MAP:
                renames[col] = self.STANDARD_LAYOUT_MAP[col]
            elif re.match(r'^Q\d', str(col)):
                renames[col] = f'CS_{col}'   # questions this report does not use
        self.df = self.df.rename(columns=renames)
        self.questions = dict(self.questions)
        for code in ('Q2_7', 'Q7_1', 'Q8_1', 'Q9', 'Q10', 'Q14', 'Q15', 'Q18', 'Q19', 'Q20'):
            self.questions.pop(code, None)
        self.questions.update(self.STANDARD_LAYOUT_LABELS)

    def detect_and_clean_csv_format(self):
        """Auto-detect CSV format and clean metadata rows"""
        _progress("🔍 Auto-detecting CSV format...")
        
        # Clean column names first
        self.df.columns = [col.split('"')[0] if '"' in col else col for col in self.df.columns]
        
        # Find the first row that looks like actual data
        data_start_row = self.find_data_start_row()
        
        if data_start_row > 0:
            _progress(f"📋 Detected metadata rows: {data_start_row}, removing...")
            self.df = self.df.iloc[data_start_row:].reset_index(drop=True)
        else:
            _progress("📋 No metadata rows detected, using all data")
        
        # Clean column names again after row removal
        self.df.columns = [col.split('"')[0] if '"' in col else col for col in self.df.columns]
    
    def find_data_start_row(self):
        """Find the first row that contains actual survey data"""
        for i in range(min(25, len(self.df))):  # Check first 25 rows max
            row = self.df.iloc[i]
            
            # Check if this row looks like data (has responses, not metadata)
            if self.is_data_row(row):
                return i
        
        return 0  # If no data row found, assume data starts from beginning
    
    def is_data_row(self, row):
        """Check if a row contains actual survey data"""
        # Look for common data indicators
        data_indicators = [
            # Date patterns (survey completion dates)
            any(str(cell).count('-') == 2 and len(str(cell)) >= 8 for cell in row if pd.notna(cell)),
            # Response patterns (Strongly Agree, Agree, etc.)
            any(str(cell).lower() in ['strongly agree', 'agree', 'neutral', 'disagree', 'strongly disagree'] for cell in row if pd.notna(cell)),
            # Numeric responses
            any(str(cell).isdigit() and int(cell) > 0 and int(cell) < 100 for cell in row if pd.notna(cell)),
            # Email patterns
            any('@' in str(cell) for cell in row if pd.notna(cell)),
            # Course codes (like 0161-004)
            any(str(cell).count('-') == 1 and len(str(cell)) >= 6 and str(cell)[:4].isdigit() for cell in row if pd.notna(cell))
        ]
        
        # If we find at least 2 data indicators, this is likely a data row
        return sum(data_indicators) >= 2
    
    def standardize_columns(self):
        """Standardize column names for different CSV formats"""
        _progress("🔧 Standardizing column names...")
        
        # Find and map essential columns
        self.map_essential_columns()
        
        # Map survey question columns
        self.map_survey_questions()
        
        # Validate required columns for separation method
        self.validate_separation_columns()
    
    def map_essential_columns(self):
        """Map essential columns (Course Title, Instructor, Course Code)"""
        # Define possible column name variations
        essential_mappings = {
            'CourseTitle': [
                'Course Title', 'CourseTitle', 'course_title', 'course title',
                'Course Name', 'CourseName', 'course_name', 'course name',
                'Title', 'title', 'Subject', 'subject'
            ],
            'Instructor': [
                'Instructor', 'instructor', 'Facilitator', 'facilitator',
                'Teacher', 'teacher', 'Professor', 'professor',
                'Course Instructor', 'course_instructor', 'course instructor',
                'Q1', 'q1'  # Sometimes facilitator is in Q1
            ],
            'CourseCode': [
                'Full Course Code', 'CourseCode', 'course_code', 'course code',
                'Course Code', 'course_code', 'Code', 'code',
                'Course Number', 'course_number', 'course number',
                'Short Course Code', 'short_course_code', 'short course code'
            ],
            'StartDate': [
                'StartDate', 'start_date', 'start date', 'Start Date',
                'Course Start', 'course_start', 'course start',
                'Semester Start', 'semester_start', 'semester start'
            ],
            'EndDate': [
                'EndDate', 'end_date', 'end date', 'End Date',
                'Course End', 'course_end', 'course end',
                'Semester End', 'semester_end', 'semester end'
            ],
            'RecordedDate': [
                'RecordedDate', 'recorded_date', 'recorded date', 'Recorded Date',
                'Response Date', 'response_date', 'response date',
                'Submission Date', 'submission_date', 'submission date'
            ]
        }
        
        # Find and map columns
        for standard_name, possible_names in essential_mappings.items():
            if standard_name not in self.df.columns:
                for possible_name in possible_names:
                    if possible_name in self.df.columns:
                        self.df[standard_name] = self.df[possible_name]
                        _progress(f"✅ Mapped '{possible_name}' → '{standard_name}'")
                        break
        
        # Special handling for Q1 as instructor when Instructor column is empty or doesn't exist
        if 'Q1' in self.df.columns:
            # Check if Q1 contains instructor names (not survey responses)
            sample_q1 = self.df['Q1'].dropna().head(5)
            if len(sample_q1) > 0:
                # If Q1 contains names (not Likert scale responses), use it as instructor
                q1_sample = str(sample_q1.iloc[0]).lower()
                if not any(scale in q1_sample for scale in ['strongly agree', 'agree', 'neutral', 'disagree', 'strongly disagree']):
                    # Q1 is the facilitator the student chose. Exports may also carry a
                    # sparsely filled embedded-data Instructor column, so prefer Q1 and
                    # fall back to Instructor only where Q1 is blank.
                    q1 = self.df['Q1'].where(self.df['Q1'].astype(str).str.strip() != '')
                    if 'Instructor' in self.df.columns:
                        self.df['Instructor'] = q1.fillna(self.df['Instructor'])
                    else:
                        self.df['Instructor'] = q1

        # Special handling for schedule exports (non-survey schema).
        # This allows schedule sheets to run through Instructor Section Reports.
        schedule_markers = {'Course Number & Section', 'Course Name', 'D1 Term Code'}
        if schedule_markers.issubset(set(self.df.columns)):
            _progress("📋 Detected schedule-style CSV; applying schedule column mapping...")

            if 'CourseTitle' not in self.df.columns and 'Course Name' in self.df.columns:
                self.df['CourseTitle'] = self.df['Course Name']
                _progress("✅ Mapped 'Course Name' → 'CourseTitle'")

            if 'CourseCode' not in self.df.columns and 'D1 Term Code' in self.df.columns:
                self.df['CourseCode'] = self.df['D1 Term Code']
                _progress("✅ Mapped 'D1 Term Code' → 'CourseCode'")

            if 'StartDate' not in self.df.columns and 'Start Date' in self.df.columns:
                self.df['StartDate'] = self.df['Start Date']
                _progress("✅ Mapped 'Start Date' → 'StartDate'")

            if 'EndDate' not in self.df.columns and 'End Date' in self.df.columns:
                self.df['EndDate'] = self.df['End Date']
                _progress("✅ Mapped 'End Date' → 'EndDate'")

            # Parse "0100-011" into course and section fields expected by reporting.
            if 'Course Number & Section' in self.df.columns:
                split_vals = self.df['Course Number & Section'].astype(str).str.extract(
                    r'^\s*([0-9A-Za-z]+)\s*[-_ ]\s*([0-9A-Za-z]+)\s*$'
                )
                if 'CourseNumber' not in self.df.columns:
                    self.df['CourseNumber'] = split_vals[0].fillna(self.df['Course Number & Section'])
                    _progress("✅ Parsed 'Course Number & Section' → 'CourseNumber'")
                if 'SectionNumber' not in self.df.columns:
                    self.df['SectionNumber'] = split_vals[1].fillna('')
                    _progress("✅ Parsed 'Course Number & Section' → 'SectionNumber'")

            # No instructor exists in schedule files; use course title as grouping surrogate.
            if 'Instructor' not in self.df.columns or self.df['Instructor'].dropna().empty:
                self.df['Instructor'] = self.df.get('CourseTitle', self.df.get('Course Name', '')).astype(str)
                _progress("✅ Created 'Instructor' from course title for schedule-based instructor reports")
    
    def map_survey_questions(self):
        """Map survey question columns to standard format"""
        _progress("📝 Mapping survey questions...")
        
        # Get all columns that look like questions
        question_columns = [col for col in self.df.columns if self.is_question_column(col)]
        
        # Map questions based on content analysis
        for col in question_columns:
            mapped_name = self.analyze_and_map_question(col)
            if mapped_name and mapped_name not in self.df.columns:
                self.df[mapped_name] = self.df[col]
                _progress(f"✅ Mapped question '{col}' → '{mapped_name}'")
    
    def is_question_column(self, col_name):
        """Check if a column looks like a survey question"""
        col_lower = col_name.lower()
        
        # Skip essential columns
        if col_lower in ['course title', 'instructor', 'facilitator', 'course code', 'course number']:
            return False
        
        # Look for question patterns
        question_patterns = [
            col_lower.startswith('q'),  # Q1, Q2_1, etc.
            'question' in col_lower,
            'response' in col_lower,
            'rating' in col_lower,
            'evaluation' in col_lower,
            'feedback' in col_lower,
            'comment' in col_lower
        ]
        
        return any(question_patterns)
    
    def analyze_and_map_question(self, col_name):
        """Analyze question content and map to standard question code"""
        col_lower = col_name.lower()
        
        # Sample some responses to understand the question type
        sample_responses = self.df[col_name].dropna().head(10).astype(str).str.lower()
        
        # Map based on content analysis
        if any('instructor' in col_lower or 'facilitator' in col_lower for _ in [1]):
            if any('clear' in col_lower or 'expect' in col_lower for _ in [1]):
                return 'Q2_1'
            elif any('communicat' in col_lower or 'effect' in col_lower for _ in [1]):
                return 'Q2_2'
            elif any('interest' in col_lower or 'inspire' in col_lower for _ in [1]):
                return 'Q2_3'
            elif any('feedback' in col_lower or 'progress' in col_lower for _ in [1]):
                return 'Q2_4'
            elif any('support' in col_lower or 'concern' in col_lower for _ in [1]):
                return 'Q2_5'
            elif any('journey' in col_lower or 'support' in col_lower for _ in [1]):
                return 'Q2_6'
            elif any('overall' in col_lower or 'effective' in col_lower for _ in [1]):
                return 'Q2_7'
            elif any('comment' in col_lower or 'feedback' in col_lower for _ in [1]):
                return 'Q3'
        
        elif any('course' in col_lower for _ in [1]):
            if any('description' in col_lower or 'reflect' in col_lower for _ in [1]):
                return 'Q4_1'
            elif any('organiz' in col_lower or 'present' in col_lower for _ in [1]):
                return 'Q4_3'
            elif any('material' in col_lower or 'knowledge' in col_lower for _ in [1]):
                return 'Q4_4'
            elif any('assign' in col_lower or 'facilitat' in col_lower for _ in [1]):
                return 'Q4_5'
            elif any('satisf' in col_lower or 'experience' in col_lower for _ in [1]):
                return 'Q4_6'
            elif any('recommend' in col_lower for _ in [1]):
                return 'Q4_7'
            elif any('comment' in col_lower or 'feedback' in col_lower for _ in [1]):
                return 'Q5'
        
        elif any('useful' in col_lower or 'helpful' in col_lower for _ in [1]):
            if any('video' in col_lower or 'lecture' in col_lower for _ in [1]):
                return 'Q6_1'
            elif any('slide' in col_lower or 'transcript' in col_lower for _ in [1]):
                return 'Q6_2'
            elif any('interactive' in col_lower or 'coding' in col_lower for _ in [1]):
                return 'Q6_4'
            elif any('assign' in col_lower for _ in [1]):
                return 'Q6_5'
        
        elif any('hour' in col_lower or 'time' in col_lower for _ in [1]):
            return 'Q7_1'
        
        elif any('office' in col_lower or 'attend' in col_lower for _ in [1]):
            return 'Q8_1'
        
        elif any('difficult' in col_lower or 'level' in col_lower for _ in [1]):
            return 'Q11'
        
        elif any('employment' in col_lower or 'work' in col_lower for _ in [1]):
            return 'Q17'
        
        elif any('education' in col_lower or 'degree' in col_lower for _ in [1]):
            return 'Q21'
        
        # If we can't map it, return None
        return None
    
    def validate_separation_columns(self):
        """Validate that required columns exist for the separation method"""
        if self.separation_method == 'facilitator':
            if 'Instructor' not in self.df.columns and 'Facilitator' not in self.df.columns:
                raise ValueError("No facilitator/instructor column found. Please ensure your CSV has a column for Course Facilitator/Instructor.")
            if 'Instructor' in self.df.columns:
                self.df['Facilitator'] = self.df['Instructor']
        
        elif self.separation_method == 'course_title':
            if 'CourseTitle' not in self.df.columns:
                raise ValueError("No course title column found. Please ensure your CSV has a 'Course Title' column.")
        
        elif self.separation_method == 'course_code':
            if 'CourseCode' not in self.df.columns:
                raise ValueError("No course code column found. Please ensure your CSV has a 'Full Course Code' column.")
    
    def get_group_column(self):
        """Get the column name used for grouping based on separation method"""
        if self.separation_method == 'facilitator':
            return 'Facilitator'
        elif self.separation_method == 'course_title':
            return 'CourseTitle'
        elif self.separation_method == 'course_code':
            return 'CourseCode'
        else:
            return None
    
    def identify_groups(self):
        """Identify unique groups based on separation method"""
        if self.separation_method == 'facilitator':
            groups = self.df['Facilitator'].dropna().unique()
            groups = [g for g in groups if str(g).strip() != '']
            group_name = "facilitators"
        elif self.separation_method == 'course_title':
            groups = self.df['CourseTitle'].dropna().unique()
            groups = [g for g in groups if str(g).strip() != '']
            group_name = "course titles"
        elif self.separation_method == 'course_code':
            groups = self.df['CourseCode'].dropna().unique()
            groups = [g for g in groups if str(g).strip() != '']
            group_name = "course codes"
        else:
            raise ValueError(f"Invalid separation method: {self.separation_method}")
        
        self.groups = groups
        
        _progress(f"\n📋 Found {len(groups)} unique {group_name}:")
        for i, group in enumerate(groups, 1):
            if self.separation_method == 'facilitator':
                count = len(self.df[self.df['Facilitator'] == group])
            elif self.separation_method == 'course_title':
                count = len(self.df[self.df['CourseTitle'] == group])
            elif self.separation_method == 'course_code':
                count = len(self.df[self.df['CourseCode'] == group])
            _progress(f"   {i}. {group} ({count} responses)")
        
        return groups
    
    def create_output_directory(self):
        """Create output directory for reports"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            _progress(f"📁 Created output directory: {self.output_dir}")
    
    def analyze_group_data(self, group):
        """Analyze data for a specific group (facilitator, course title, or course code)"""
        if self.separation_method == 'facilitator':
            group_data = self.df[self.df['Facilitator'] == group].copy()
        elif self.separation_method == 'course_title':
            group_data = self.df[self.df['CourseTitle'] == group].copy()
        elif self.separation_method == 'course_code':
            group_data = self.df[self.df['CourseCode'] == group].copy()
        else:
            raise ValueError(f"Invalid separation method: {self.separation_method}")
        
        if len(group_data) == 0:
            return None
        
        analysis = {
            'group_name': group,
            'separation_method': self.separation_method,
            'total_responses': len(group_data),
            'responses': {}
        }
        
        # Add relevant metadata based on separation method
        if self.separation_method == 'facilitator':
            analysis['courses'] = group_data['CourseTitle'].dropna().unique().tolist() if 'CourseTitle' in group_data.columns else []
            analysis['course_numbers'] = group_data['CourseNumber'].dropna().unique().tolist() if 'CourseNumber' in group_data.columns else []
            analysis['section_numbers'] = group_data['SectionNumber'].dropna().unique().tolist() if 'SectionNumber' in group_data.columns else []
            analysis['course_codes'] = group_data['CourseCode'].dropna().unique().tolist() if 'CourseCode' in group_data.columns else []
        elif self.separation_method == 'course_title':
            analysis['instructors'] = group_data['Instructor'].dropna().unique().tolist() if 'Instructor' in group_data.columns else []
            analysis['course_codes'] = group_data['CourseCode'].dropna().unique().tolist() if 'CourseCode' in group_data.columns else []
        elif self.separation_method == 'course_code':
            analysis['course_titles'] = group_data['CourseTitle'].dropna().unique().tolist() if 'CourseTitle' in group_data.columns else []
            analysis['instructors'] = group_data['Instructor'].dropna().unique().tolist() if 'Instructor' in group_data.columns else []
        
        # Add date information for all separation methods
        analysis['start_dates'] = group_data['StartDate'].dropna().unique().tolist() if 'StartDate' in group_data.columns else []
        analysis['end_dates'] = group_data['EndDate'].dropna().unique().tolist() if 'EndDate' in group_data.columns else []
        analysis['recorded_dates'] = group_data['RecordedDate'].dropna().unique().tolist() if 'RecordedDate' in group_data.columns else []
        
        # Analyze each question
        for q_code, q_desc in self.questions.items():
            if q_code in group_data.columns:
                responses = group_data[q_code].dropna()
                
                if len(responses) > 0:
                    if q_code in ['Q7_1', 'Q8_1']:  # Numeric questions
                        numeric_responses = pd.to_numeric(responses, errors='coerce').dropna()
                        if len(numeric_responses) > 0:
                            analysis['responses'][q_code] = {
                                'question': q_desc,
                                'type': 'numeric',
                                'mean': numeric_responses.mean(),
                                'median': numeric_responses.median(),
                                'std': numeric_responses.std(),
                                'min': numeric_responses.min(),
                                'max': numeric_responses.max(),
                                'count': len(numeric_responses),
                                'values': numeric_responses.tolist()
                            }
                    else:  # Categorical/text questions
                        if q_code in ['Q3', 'Q5', 'Q12', 'Q13', 'Q14', 'Q15', 'Q18']:  # Text questions
                            analysis['responses'][q_code] = {
                                'question': q_desc,
                                'type': 'text',
                                'count': len(responses),
                                'responses': responses.tolist()
                            }
                        else:  # Categorical questions
                            response_counts = count_answers(responses, self._answer_options(q_code))
                            total_responses = len(responses)
                            analysis['responses'][q_code] = {
                                'question': q_desc,
                                'type': 'categorical',
                                'count': total_responses,
                                'distribution': dict(response_counts),
                                'percentages': {k: (v/total_responses)*100 for k, v in response_counts.items()},
                                'most_common': response_counts.most_common(5)
                            }
        
        return analysis
    
    def _answer_options(self, q_code):
        """Single answer options for a question across the whole file (cached)."""
        cache = self.__dict__.setdefault('_option_cache', {})
        if q_code not in cache:
            column = self.df[q_code] if q_code in self.df.columns else []
            cache[q_code] = single_options(column)
        return cache[q_code]

    def analyze_course_specific_data(self, facilitator_name, course_title):
        """Analyze data for a specific facilitator and course combination"""
        # Filter data for this specific facilitator and course
        if self.separation_method == 'facilitator':
            group_data = self.df[(self.df['Instructor'] == facilitator_name) & 
                               (self.df['CourseTitle'] == course_title)].copy()
        else:
            return None
        
        if len(group_data) == 0:
            return None
        
        analysis = {
            'group_name': facilitator_name,
            'separation_method': self.separation_method,
            'total_responses': len(group_data),
            'responses': {},
            'courses': [course_title],  # Single course
            'course_numbers': group_data['CourseNumber'].dropna().unique().tolist() if 'CourseNumber' in group_data.columns else [],
            'section_numbers': group_data['SectionNumber'].dropna().unique().tolist() if 'SectionNumber' in group_data.columns else [],
            'course_codes': group_data['CourseCode'].dropna().unique().tolist() if 'CourseCode' in group_data.columns else []
        }
        
        # Add date information
        analysis['start_dates'] = group_data['StartDate'].dropna().unique().tolist() if 'StartDate' in group_data.columns else []
        analysis['end_dates'] = group_data['EndDate'].dropna().unique().tolist() if 'EndDate' in group_data.columns else []
        analysis['recorded_dates'] = group_data['RecordedDate'].dropna().unique().tolist() if 'RecordedDate' in group_data.columns else []
        
        # Analyze each question
        for q_code, q_desc in self.questions.items():
            if q_code in group_data.columns:
                responses = group_data[q_code].dropna()
                
                if len(responses) > 0:
                    # Determine question type
                    if self.is_numeric_question(q_desc):
                        try:
                            numeric_responses = pd.to_numeric(responses, errors='coerce').dropna()
                            if len(numeric_responses) > 0:
                                analysis['responses'][q_code] = {
                                    'question': q_desc,
                                    'type': 'numeric',
                                    'mean': numeric_responses.mean(),
                                    'median': numeric_responses.median(),
                                    'std': numeric_responses.std(),
                                    'min': numeric_responses.min(),
                                    'max': numeric_responses.max(),
                                    'count': len(numeric_responses),
                                    'values': numeric_responses.tolist()
                                }
                            else:
                                # Fallback to categorical if numeric conversion fails
                                response_counts = count_answers(responses, self._answer_options(q_code))
                                total_responses = len(responses)
                                analysis['responses'][q_code] = {
                                    'question': q_desc,
                                    'type': 'categorical',
                                    'count': total_responses,
                                    'distribution': dict(response_counts),
                                    'percentages': {k: (v/total_responses)*100 for k, v in response_counts.items()},
                                    'most_common': response_counts.most_common(5),
                                    'responses': responses.tolist()
                                }
                        except:
                            # Fallback to categorical if numeric conversion fails
                            response_counts = count_answers(responses, self._answer_options(q_code))
                            total_responses = len(responses)
                            analysis['responses'][q_code] = {
                                'question': q_desc,
                                'type': 'categorical',
                                'count': total_responses,
                                'distribution': dict(response_counts),
                                'percentages': {k: (v/total_responses)*100 for k, v in response_counts.items()},
                                'most_common': response_counts.most_common(5),
                                'responses': responses.tolist()
                            }
                    else:
                        # Categorical question
                        response_counts = count_answers(responses, self._answer_options(q_code))
                        total_responses = len(responses)
                        analysis['responses'][q_code] = {
                            'question': q_desc,
                            'type': 'categorical',
                            'count': total_responses,
                            'distribution': dict(response_counts),
                            'percentages': {k: (v/total_responses)*100 for k, v in response_counts.items()},
                            'most_common': response_counts.most_common(5),
                            'responses': responses.tolist()
                        }
        
        return analysis
    
    def is_numeric_question(self, question_text):
        """Check if a question is numeric based on its description"""
        question_lower = question_text.lower()
        return any(keyword in question_lower for keyword in ['hour', 'time', 'week', 'attend', 'numeric', 'number', 'count'])
    
    def get_all_response_options(self, question_text):
        """Get all possible response options for a question"""
        # Define all possible response options for different question types
        if 'Q2_' in question_text or 'Q4_' in question_text or 'facilitator' in question_text.lower() or 'course content' in question_text.lower():
            return [
                'Strongly Agree',
                'Agree', 
                'Neutral',
                'Disagree',
                'Strongly Disagree'
            ]
        elif 'useful' in question_text.lower() or 'Q6_' in question_text:
            return [
                'Very useful',
                'Somewhat useful',
                'Neutral',
                'Not very useful',
                'Not useful at all'
            ]
        elif 'interested' in question_text.lower() or 'interest in attending' in question_text.lower() or 'Q9' in question_text:
            return [
                'Very interested',
                'Somewhat interested',
                'Neutral',
                'Not very interested',
                'Not interested at all'
            ]
        elif 'helpful' in question_text.lower() or 'Q10' in question_text:
            return [
                'Very helpful',
                'Somewhat helpful',
                'Neutral',
                'Not very helpful',
                'Not helpful at all'
            ]
        elif 'difficulty' in question_text.lower() or 'Q11' in question_text:
            return [
                'Too easy',
                'The right level',
                'Too difficult',
                'Other, please comment:'
            ]
        elif 'Q12' in question_text or 'Q13' in question_text or 'Q14' in question_text:
            # These are open-ended text questions, return empty list
            return []
        elif 'employment' in question_text.lower() or 'Q17' in question_text:
            return [
                'Working full-time',
                'Working part-time',
                'Unemployed',
                'Self-employed',
                'Other, please specify'
            ]
        elif 'education' in question_text.lower() or 'Q21' in question_text:
            return [
                'High School',
                'Diploma or Certificate',
                'Associate  and/or Bachelor Degree',
                'Applied Master Degree',
                'Research-based Master Degree',
                'PhD',
                'Professional Degree (e.g., Doctor of Medicine, Pharmacy, Law)'
            ]
        elif 'experience' in question_text.lower() or 'Q19' in question_text:
            return [
                'Less than 1 year',
                '1-2 years',
                '3-5 years',
                '5-9 years',
                '10-14 years',
                '15+ years'
            ]
        elif 'affiliation' in question_text.lower() or 'Q22' in question_text:
            return ['Yes', 'No']
        elif 'testimonial' in question_text.lower() or 'Q24' in question_text:
            return [
                'Yes',
                'No'
            ]
        else:
            # For other questions, return common options
            return [
                'Yes',
                'No',
                'Neutral',
                'Other'
            ]
    
    def create_vertical_table_from_data(self, data, question_type):
        """Create a vertical table layout from response data"""
        if data.get('privacy_suppressed'):
            return Paragraph(disclosure_suppression_notice(), self.styles['CustomBody'])
        if question_type == 'categorical':
            # Define all possible response options for different question types
            all_options = self.get_all_response_options(data['question'])
            
            # Create vertical table data
            table_data = [['Response', 'Count', 'Percentage']]  # Header row
            
            # Keep any observed answers that are not part of the predefined scale.
            all_options = list(all_options) + [
                str(opt) for opt in data['distribution']
                if str(opt).strip() and str(opt) not in all_options
            ]

            # Add each option as a row
            for option in all_options:
                count = data['distribution'].get(option, 0)
                percentage = (count / data['count']) * 100 if data['count'] > 0 else 0
                table_data.append([option, str(count), f"{percentage:.1f}%"])
            
            
        elif question_type == 'numeric':
            table_data = [
                ['Metric', 'Value'],
                ['Average', f"{data['mean']:.1f}"],
                ['Median', f"{data['median']:.1f}"],
                ['Min', f"{data['min']:.1f}"],
                ['Max', f"{data['max']:.1f}"],
                ['Total', str(data['count'])]
            ]
        
        # Create table with appropriate column widths
        if question_type == 'categorical':
            table = Table(table_data, colWidths=[4*inch, 1*inch, 1*inch])
        else:
            table = Table(table_data, colWidths=[1.5*inch, 1*inch])
        
        if question_type == 'categorical':
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),  # Left align response column
                ('ALIGN', (1, 0), (-1, -1), 'CENTER'),  # Center align count and percentage
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')
            ]))
        else:
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')
            ]))
        
        return table
    
    def create_likert_horizontal_table(self, analysis, question_group, group_name):
        """Create horizontal table with Likert scales as columns and statements as rows"""
        questions = []
        if question_group == 'facilitator':
            questions = ['Q2_1', 'Q2_2', 'Q2_3', 'Q2_4', 'Q2_5', 'Q2_6', 'Q2_7']
        elif question_group == 'course':
            questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6', 'Q4_7']
        elif question_group == 'component':
            questions = ['Q6_1', 'Q6_2', 'Q6_3', 'Q6_4', 'Q6_5', 'Q6_6']
        
        # Response scale for this group, ordered from least to most positive.
        if question_group == 'component':
            likert_options = ['Not useful at all', 'Not very useful', 'Neutral', 'Somewhat useful', 'Very useful']
        else:
            likert_options = ['Strongly Disagree', 'Disagree', 'Neutral', 'Agree', 'Strongly Agree']

        cell_style = ParagraphStyle('TableCell', parent=self.styles['Normal'], fontName='Helvetica',
                                    fontSize=7, leading=8.5)
        head_style = ParagraphStyle('TableHead', parent=cell_style, fontName='Helvetica-Bold',
                                    alignment=TA_CENTER)

        # Create table header
        table_data = [[Paragraph('Statement', ParagraphStyle('TableHeadLeft', parent=head_style, alignment=TA_LEFT))]
                      + [Paragraph(opt, head_style) for opt in likert_options]
                      + [Paragraph('Total', head_style)]]
        
        # Add each question as a row
        for q_code in questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    # Statement text wraps inside its cell instead of being truncated.
                    row = [Paragraph(xml_escape(str(data['question'])), cell_style)]
                    total_responses = data['count']
                    
                    # Add counts for each Likert option
                    for option in likert_options:
                        count = data['distribution'].get(option, 0)
                        percentage = (count / total_responses) * 100 if total_responses > 0 else 0
                        row.append(f"{count} ({percentage:.1f}%)")
                    
                    # Add total
                    row.append(str(total_responses))
                    table_data.append(row)
        
        # Create table with appropriate column widths
        # A4 with 1-inch margins leaves ~6.27in; keep the table inside it.
        col_widths = [2.05*inch] + [0.72*inch] * len(likert_options) + [0.55*inch]
        table = Table(table_data, colWidths=col_widths)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),  # Statement column left-aligned
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),  # Data columns center-aligned
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        
        return table
    
    def generate_executive_summary(self, analysis):
        """Build the executive summary from fixed rules on the rating counts.

        No AI is involved: each line is a template filled with percentages, using
        thresholds of 80% / 60% positive and 10 / 5 responses. Comments are not read.
        """
        summary_points = []
        
        # Calculate overall satisfaction metrics
        facilitator_satisfaction = self.calculate_satisfaction_score(analysis, 'facilitator')
        course_satisfaction = self.calculate_satisfaction_score(analysis, 'course')
        
        # Overall performance assessment
        if facilitator_satisfaction >= 80:
            summary_points.append(f"<b>Excellent Facilitator Performance:</b> {facilitator_satisfaction:.1f}% positive rating")
        elif facilitator_satisfaction >= 60:
            summary_points.append(f"<b>Good Facilitator Performance:</b> {facilitator_satisfaction:.1f}% positive rating")
        else:
            summary_points.append(f"<b>Facilitator Performance:</b> {facilitator_satisfaction:.1f}% positive rating")
        
        if course_satisfaction >= 80:
            summary_points.append(f"<b>Excellent Course Quality:</b> {course_satisfaction:.1f}% positive rating")
        elif course_satisfaction >= 60:
            summary_points.append(f"<b>Good Course Quality:</b> {course_satisfaction:.1f}% positive rating")
        else:
            summary_points.append(f"<b>Course Quality:</b> {course_satisfaction:.1f}% positive rating")
        
        # Response volume assessment
        if analysis['total_responses'] >= 10:
            summary_points.append(f"<b>Strong Response Volume:</b> {analysis['total_responses']} responses provide reliable insights")
        elif analysis['total_responses'] >= 5:
            summary_points.append(f"<b>Moderate Response Volume:</b> {analysis['total_responses']} responses provide some insights")
        else:
            summary_points.append(f"<b>Limited Response Volume:</b> {analysis['total_responses']} responses - consider additional feedback collection")
        
        
        # Positive highlights
        highlights = self.identify_positive_highlights(analysis)
        if highlights:
            summary_points.append(f"<b>Strengths:</b> {', '.join(highlights[:3])}")
        
        # Key strengths from comment analysis (omitted below the reporting threshold)
        if not below_threshold(analysis['total_responses']):
            key_strengths = self.extract_key_strengths(analysis)
            if key_strengths:
                summary_points.append(f"<b>Key Strengths:</b> {', '.join(key_strengths[:3])}")

            improvement_areas = self.extract_improvement_areas(analysis)
            if improvement_areas:
                summary_points.append(f"<b>Areas for Improvement:</b> {', '.join(improvement_areas[:3])}")
        
        # Testimonial willingness
        testimonial_rate = self.calculate_testimonial_rate(analysis)
        if testimonial_rate > 0:
            summary_points.append(f"<b>Student Advocacy:</b> {testimonial_rate:.1f}% of students willing to provide testimonials")
        
        return summary_points
    
    def calculate_satisfaction_score(self, analysis, category):
        """Calculate overall satisfaction score for facilitator or course"""
        if category == 'facilitator':
            questions = ['Q2_1', 'Q2_2', 'Q2_3', 'Q2_4', 'Q2_5', 'Q2_6', 'Q2_7']
        elif category == 'course':
            questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6', 'Q4_7']
        else:
            return 0
        
        total_score = 0
        question_count = 0
        
        for q_code in questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    positive_responses = ['Strongly Agree', 'Agree']
                    positive_count = sum(data['distribution'].get(resp, 0) for resp in positive_responses)
                    if data['count'] > 0:
                        score = (positive_count / data['count']) * 100
                        total_score += score
                        question_count += 1
        
        return total_score / question_count if question_count > 0 else 0
    
    def identify_key_concerns(self, analysis):
        """Identify key areas of concern from survey responses"""
        concerns = []
        
        # Check for low satisfaction in facilitator questions
        facilitator_questions = ['Q2_1', 'Q2_2', 'Q2_3', 'Q2_4', 'Q2_5', 'Q2_6', 'Q2_7']
        for q_code in facilitator_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    negative_responses = ['Strongly Disagree', 'Disagree']
                    negative_count = sum(data['distribution'].get(resp, 0) for resp in negative_responses)
                    if data['count'] > 0 and (negative_count / data['count']) > 0.3:  # More than 30% negative
                        concerns.append("Facilitator communication")
                        break
        
        # Check for low satisfaction in course questions
        course_questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6', 'Q4_7']
        for q_code in course_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    negative_responses = ['Strongly Disagree', 'Disagree']
                    negative_count = sum(data['distribution'].get(resp, 0) for resp in negative_responses)
                    if data['count'] > 0 and (negative_count / data['count']) > 0.3:  # More than 30% negative
                        concerns.append("Course content quality")
                        break
        
        # Check for low usefulness ratings
        usefulness_questions = ['Q5_1', 'Q5_2', 'Q5_3', 'Q5_4', 'Q5_5']
        for q_code in usefulness_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    low_ratings = ['Not useful', 'Somewhat useful']
                    low_count = sum(data['distribution'].get(resp, 0) for resp in low_ratings)
                    if data['count'] > 0 and (low_count / data['count']) > 0.4:  # More than 40% low ratings
                        concerns.append("Course material usefulness")
                        break
        
        return list(set(concerns))  # Remove duplicates
    
    def identify_positive_highlights(self, analysis):
        """Identify positive highlights from survey responses"""
        highlights = []
        
        # Check for high satisfaction in facilitator questions
        facilitator_questions = ['Q2_1', 'Q2_2', 'Q2_3', 'Q2_4', 'Q2_5', 'Q2_6', 'Q2_7']
        positive_count = 0
        total_questions = 0
        
        for q_code in facilitator_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    positive_responses = ['Strongly Agree', 'Agree']
                    pos_count = sum(data['distribution'].get(resp, 0) for resp in positive_responses)
                    if data['count'] > 0 and (pos_count / data['count']) > 0.7:  # More than 70% positive
                        positive_count += 1
                    total_questions += 1
        
        if total_questions > 0 and (positive_count / total_questions) > 0.6:
            highlights.append("Strong facilitator performance")
        
        # Check for high usefulness ratings
        usefulness_questions = ['Q5_1', 'Q5_2', 'Q5_3', 'Q5_4', 'Q5_5']
        high_usefulness = 0
        total_usefulness = 0
        
        for q_code in usefulness_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    high_ratings = ['Very useful', 'Extremely useful']
                    high_count = sum(data['distribution'].get(resp, 0) for resp in high_ratings)
                    if data['count'] > 0 and (high_count / data['count']) > 0.6:  # More than 60% high ratings
                        high_usefulness += 1
                    total_usefulness += 1
        
        if total_usefulness > 0 and (high_usefulness / total_usefulness) > 0.5:
            highlights.append("Highly useful course materials")
        
        return highlights
    
    def calculate_testimonial_rate(self, analysis):
        """Calculate percentage of students willing to provide testimonials"""
        if 'Q24' in analysis['responses']:
            data = analysis['responses']['Q24']
            if data['type'] == 'categorical':
                yes_count = data['distribution'].get('Yes', 0)
                no_count = data['distribution'].get('No', 0)
                total = yes_count + no_count
                return (yes_count / total) * 100 if total > 0 else 0
        return 0
    
    def generate_kpi_section(self, analysis):
        """Generate Key Performance Indicators table"""
        facilitator_score = self.calculate_satisfaction_score(analysis, 'facilitator')
        course_score = self.calculate_satisfaction_score(analysis, 'course')
        testimonial_rate = self.calculate_testimonial_rate(analysis)
        
        # Calculate average study time if available
        avg_study_time = 0
        if 'Q7_1' in analysis['responses']:
            study_data = analysis['responses']['Q7_1']
            if 'mean' in study_data and study_data['mean']:
                avg_study_time = study_data['mean']
        
        kpi_data = [
            ['Metric', 'Score', 'Status'],
            ['Facilitator Satisfaction', f"{facilitator_score:.1f}%", self.get_performance_status(facilitator_score)],
            ['Course Quality', f"{course_score:.1f}%", self.get_performance_status(course_score)],
            ['Testimonial Willingness', f"{testimonial_rate:.1f}%", self.get_performance_status(testimonial_rate)],
            ['Average Study Time', f"{avg_study_time:.1f} hrs/week", 'N/A']
        ]
        
        kpi_table = Table(kpi_data, colWidths=[2.5*inch, 1.5*inch, 1.5*inch])
        kpi_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')
        ]))
        
        return kpi_table
    
    def get_performance_status(self, score):
        """Get performance status based on score"""
        if score >= 80:
            return "Excellent"
        elif score >= 60:
            return "Good"
        elif score >= 40:
            return "Fair"
        else:
            return "Below Average"
    
    def analyze_question_group(self, analysis, questions, group_type):
        """Analyze a group of questions and return formatted content"""
        from reportlab.platypus import KeepTogether
        
        content = []
        
        for q_code in questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                
                # Question title
                content.append(Paragraph(data['question'], self.styles['CustomSubHeading']))
                
                if data['type'] == 'categorical':
                    # Create table
                    table = self.create_vertical_table_from_data(data, 'categorical')
                    content.append(table)
                    
                    # Add performance indicator
                    positive_responses = ['Strongly Agree', 'Agree']
                    positive_count = sum(data['distribution'].get(resp, 0) for resp in positive_responses)
                    positive_percentage = (positive_count / data['count']) * 100 if data['count'] > 0 else 0
                    
                    status = self.get_performance_status(positive_percentage)
                    content.append(Paragraph(f"<b>Performance:</b> {positive_percentage:.1f}% positive ({status})", self.styles['CustomBody']))
                    content.append(Spacer(1, 8))
        
        return KeepTogether(content)
    
    @staticmethod
    def sanitize_filename_component(value, fallback='report'):
        """Return a bounded filename component with no path semantics."""
        cleaned = re.sub(r'[^A-Za-z0-9._-]+', '_', str(value))
        cleaned = cleaned.strip('._-')
        return (cleaned or fallback)[:80]

    def _report_year(self, analysis):
        """Year shown in report titles: taken from the course dates, else the current year."""
        for key in ('start_dates', 'end_dates'):
            for value in analysis.get(key) or []:
                text = str(value)
                if len(text) >= 4 and text[:4].isdigit():
                    return text[:4]
        return str(datetime.now().year)

    def create_descriptive_filename(self, analysis):
        """Create a descriptive filename based on course metadata"""
        from datetime import datetime
        
        # Start with facilitator name
        facilitator_name = self.sanitize_filename_component(analysis['group_name'], 'facilitator')
        
        # Get course information
        course_info = []
        
        # Add course number if available
        if analysis.get('course_numbers'):
            course_numbers = [
                self.sanitize_filename_component(num, 'unknown')
                for num in analysis['course_numbers']
            ]
            course_info.append(f"Course{'-'.join(course_numbers)}")
        
        # Add section number if available
        if analysis.get('section_numbers'):
            section_numbers = [
                self.sanitize_filename_component(sec, 'unknown')
                for sec in analysis['section_numbers']
            ]
            course_info.append(f"Sec{'-'.join(section_numbers)}")
        
        # Add course code if available
        if analysis.get('course_codes'):
            course_codes = [
                self.sanitize_filename_component(code, 'unknown')
                for code in analysis['course_codes']
            ]
            course_info.append(f"Code{'-'.join(course_codes)}")
        
        # Add course title (shortened) if available
        if analysis.get('courses'):
            course_title = analysis['courses'][0]  # Use first course title
            # Shorten course title to avoid very long filenames
            if len(course_title) > 20:
                course_title = course_title[:20] + "..."
            course_title = self.sanitize_filename_component(course_title, 'course')
            course_info.append(course_title)
        
        # Add date information if available
        date_info = []
        if analysis.get('start_dates'):
            start_date = analysis['start_dates'][0]
            if isinstance(start_date, str) and len(start_date) >= 4:
                if start_date[:4].isdigit():
                    date_info.append(f"Start{start_date[:4]}")
        
        if analysis.get('end_dates'):
            end_date = analysis['end_dates'][0]
            if isinstance(end_date, str) and len(end_date) >= 4:
                if end_date[:4].isdigit():
                    date_info.append(f"End{end_date[:4]}")
        
        # If no specific dates, use current year
        if not date_info:
            current_year = datetime.now().year
            date_info.append(f"Year{current_year}")
        
        # Combine all parts
        filename_parts = [facilitator_name]
        if course_info:
            filename_parts.extend(course_info)
        if date_info:
            filename_parts.extend(date_info)
        
        # Join with underscores and add .pdf extension
        filename = "_".join(filename_parts) + "_Analysis.pdf"
        
        # Ensure filename is not too long (max 200 characters)
        if len(filename) > 200:
            # Truncate but keep the essential parts
            essential_parts = [facilitator_name]
            if course_info:
                essential_parts.append(course_info[0])  # Keep first course info
            if date_info:
                essential_parts.extend(date_info)
            filename = "_".join(essential_parts) + "_Analysis.pdf"
        
        return filename

    def _append_comment_block(self, story, heading, comments, limit=10):
        valid = [
            c for c in comments[:limit]
            if str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none', '']
        ]
        if not valid:
            return
        story.append(Paragraph(heading, self.styles['CustomHeading']))
        for comment in valid:
            story.append(Paragraph(f'"{sanitize_comment(comment)}"', self.styles['BulletPoint']))
        story.append(Spacer(1, 20))

    def _append_suppression(self, story, n):
        story.append(Paragraph("Privacy suppression", self.styles['CustomHeading']))
        story.append(Paragraph(suppression_notice(n), self.styles['CustomBody']))
        story.append(Spacer(1, 20))

    def calculate_response_rate(self, survey_responses, total_enrolled=None):
        """
        Calculate response rate if enrollment data is available
        
        True response rate = (Number of survey responses / Total enrolled students) × 100%
        
        To implement proper response rate calculation:
        1. Add enrollment data to CSV (e.g., 'TotalEnrolled' column)
        2. Map enrollment column in map_essential_columns()
        3. Extract enrollment data in analyze_group()
        4. Use this function to calculate actual response rate
        
        Args:
            survey_responses: Number of completed surveys
            total_enrolled: Total number of students enrolled in the course(s)
        
        Returns:
            tuple: (response_rate_percentage, formatted_string) or (None, error_message)
        """
        if total_enrolled is None or total_enrolled == 0:
            return None, "Enrollment data not available"
        
        if total_enrolled < survey_responses:
            return None, "Invalid data: responses exceed enrollment"
        
        response_rate = (survey_responses / total_enrolled) * 100
        return response_rate, f"{response_rate:.1f}%"
    
    def generate_group_pdf(self, analysis):
        """Generate PDF report for a group (facilitator, course title, or course code)"""
        apply_disclosure_controls(
            analysis,
            demographic_codes={'Q17', 'Q18', 'Q19', 'Q20', 'Q21', 'Q22', 'Q24'},
        )
        filename = self.create_descriptive_filename(analysis)
        filepath = os.path.join(self.output_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        story = []
        
        # Title based on separation method
        if analysis['separation_method'] == 'facilitator':
            courses = analysis.get('courses', [])
            if len(courses) == 1:
                # Single course
                title_text = f"{analysis['group_name']} - {courses[0]} - {self._report_year(analysis)}"
            else:
                title_text = f"{analysis['group_name']} - Course Analysis - {self._report_year(analysis)}"
        elif analysis['separation_method'] == 'course_title':
            title_text = f"{analysis['group_name']} - Course Analysis - {self._report_year(analysis)}"
        elif analysis['separation_method'] == 'course_code':
            title_text = f"{analysis['group_name']} - Course Code Analysis - {self._report_year(analysis)}"
        else:
            title_text = f"{analysis['group_name']} - Analysis - {self._report_year(analysis)}"
        
        title = Paragraph(title_text, self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Generation date
        date_text = f"Generated: {datetime.now().strftime('%Y-%m-%d')}"
        story.append(Paragraph(date_text, self.styles['CustomBody']))
        story.append(Spacer(1, 20))
        
        # Executive Summary
        story.append(Paragraph("Executive Summary", self.styles['CustomHeading']))
        executive_summary = self.generate_executive_summary(analysis)
        for point in executive_summary:
            story.append(Paragraph(point, self.styles['BulletPoint']))
        story.append(Spacer(1, 20))
        
        # Overview
        story.append(Paragraph("Overview", self.styles['CustomHeading']))
        
        # Overview as bullet points
        story.append(Paragraph(f"<b>Total Responses:</b> {analysis['total_responses']}", self.styles['BulletPoint']))
        
        if analysis['separation_method'] == 'facilitator':
            if analysis.get('courses'):
                story.append(Paragraph(f"<b>Courses Taught:</b> {_join_labels(analysis['courses'])}", self.styles['BulletPoint']))
            if analysis.get('course_numbers'):
                story.append(Paragraph(f"<b>Course Numbers:</b> {_join_labels(analysis['course_numbers'])}", self.styles['BulletPoint']))
            if analysis.get('section_numbers'):
                story.append(Paragraph(f"<b>Section Numbers:</b> {_join_labels(analysis['section_numbers'])}", self.styles['BulletPoint']))
        elif analysis['separation_method'] == 'course_title':
            if analysis.get('instructors'):
                story.append(Paragraph(f"<b>Instructors:</b> {_join_labels(analysis['instructors'])}", self.styles['BulletPoint']))
            if analysis.get('course_codes'):
                story.append(Paragraph(f"<b>Course Codes:</b> {_join_labels(analysis['course_codes'])}", self.styles['BulletPoint']))
        elif analysis['separation_method'] == 'course_code':
            if analysis.get('course_titles'):
                story.append(Paragraph(f"<b>Course Titles:</b> {_join_labels(analysis['course_titles'])}", self.styles['BulletPoint']))
            if analysis.get('instructors'):
                story.append(Paragraph(f"<b>Instructors:</b> {_join_labels(analysis['instructors'])}", self.styles['BulletPoint']))
        
        story.append(Paragraph(f"<b>Survey Responses:</b> {analysis['total_responses']} completed surveys received", self.styles['BulletPoint']))
        
        story.append(Spacer(1, 20))
        
        # Facilitator Performance Analysis - Horizontal Likert Table
        story.append(Paragraph("Facilitator Performance Analysis", self.styles['CustomHeading']))
        facilitator_table = self.create_likert_horizontal_table(analysis, 'facilitator', 'Facilitator Performance')
        story.append(facilitator_table)
        story.append(Spacer(1, 20))
        
        suppress_disaggregates = below_threshold(analysis['total_responses'])

        # Comments About Facilitator
        if suppress_disaggregates:
            self._append_suppression(story, analysis['total_responses'])
        elif 'Q3' in analysis['responses']:
            self._append_comment_block(
                story, "Comments About Facilitator",
                analysis['responses']['Q3']['responses'], limit=5
            )

        # Course Evaluation Analysis - Horizontal Likert Table
        story.append(Paragraph("Course Evaluation Analysis", self.styles['CustomHeading']))
        course_table = self.create_likert_horizontal_table(analysis, 'course', 'Course Evaluation')
        story.append(course_table)
        story.append(Spacer(1, 20))

        # Comments About Course
        if not suppress_disaggregates and 'Q5' in analysis['responses']:
            self._append_comment_block(
                story, "Comments About Course",
                analysis['responses']['Q5']['responses'], limit=5
            )

        # Course Components Analysis - Horizontal Likert Table
        story.append(Paragraph("Course Components Analysis", self.styles['CustomHeading']))
        component_table = self.create_likert_horizontal_table(analysis, 'component', 'Course Components')
        story.append(component_table)
        story.append(Spacer(1, 20))

        if suppress_disaggregates:
            doc.build(story)
            return filepath

        # Student Demographics Analysis
        story.append(Paragraph("Student Demographics Analysis", self.styles['CustomHeading']))
        
        # Employment status
        if 'Q17' in analysis['responses']:
            story.append(Paragraph("Employment Status", self.styles['CustomSubHeading']))
            employment_table = self.create_vertical_table_from_data(analysis['responses']['Q17'], 'categorical')
            story.append(employment_table)
            story.append(Spacer(1, 12))
        
        # Education level
        if 'Q21' in analysis['responses']:
            story.append(Paragraph("Education Level", self.styles['CustomSubHeading']))
            education_table = self.create_vertical_table_from_data(analysis['responses']['Q21'], 'categorical')
            story.append(education_table)
            story.append(Spacer(1, 12))
        
        # Study time
        if 'Q7_1' in analysis['responses']:
            story.append(Paragraph("Study Time", self.styles['CustomSubHeading']))
            study_data = analysis['responses']['Q7_1']
            if 'mean' in study_data:
                study_table = self.create_vertical_table_from_data(study_data, 'numeric')
            else:
                study_table = self.create_vertical_table_from_data(study_data, 'categorical')
            story.append(study_table)
            story.append(Spacer(1, 12))
        
        # Course difficulty
        if 'Q11' in analysis['responses']:
            story.append(Paragraph("Course Difficulty", self.styles['CustomSubHeading']))
            difficulty_table = self.create_vertical_table_from_data(analysis['responses']['Q11'], 'categorical')
            story.append(difficulty_table)
            story.append(Spacer(1, 12))
        
        # Office Hours Analysis
        story.append(Paragraph("Office Hours Analysis", self.styles['CustomHeading']))
        
        # Office hours attendance frequency
        if 'Q8_1' in analysis['responses']:
            story.append(Paragraph("Office Hours Attendance Frequency", self.styles['CustomSubHeading']))
            office_hours_data = analysis['responses']['Q8_1']
            if 'mean' in office_hours_data:
                office_hours_table = self.create_vertical_table_from_data(office_hours_data, 'numeric')
            else:
                office_hours_table = self.create_vertical_table_from_data(office_hours_data, 'categorical')
            story.append(office_hours_table)
            story.append(Spacer(1, 12))
        
        # Interest in office hours
        if 'Q9' in analysis['responses']:
            story.append(Paragraph("Interest in Attending Office Hours", self.styles['CustomSubHeading']))
            interest_table = self.create_vertical_table_from_data(analysis['responses']['Q9'], 'categorical')
            story.append(interest_table)
            story.append(Spacer(1, 12))
        
        # Helpfulness of office hours
        if 'Q10' in analysis['responses']:
            story.append(Paragraph("Helpfulness of Office Hours", self.styles['CustomSubHeading']))
            helpfulness_table = self.create_vertical_table_from_data(analysis['responses']['Q10'], 'categorical')
            story.append(helpfulness_table)
            story.append(Spacer(1, 12))
        
        story.append(Spacer(1, 20))
        
        # Course Strengths
        if 'Q12' in analysis['responses']:
            q12_data = analysis['responses']['Q12']
            if q12_data['type'] == 'text' and 'responses' in q12_data:
                self._append_comment_block(story, "Course Strengths", q12_data['responses'], limit=10)

        # Suggestions for Course Improvement
        if 'Q13' in analysis['responses']:
            q13_data = analysis['responses']['Q13']
            if q13_data['type'] == 'text' and 'responses' in q13_data:
                self._append_comment_block(story, "Suggestions for Course Improvement", q13_data['responses'], limit=10)

        # Suggestions for Facilitator Improvement
        if 'Q14' in analysis['responses']:
            q14_data = analysis['responses']['Q14']
            if q14_data['type'] == 'text' and 'responses' in q14_data:
                self._append_comment_block(story, "Suggestions for Facilitator Improvement", q14_data['responses'], limit=10)

        # Application of Learned Skills
        if 'Q15' in analysis['responses']:
            q15_data = analysis['responses']['Q15']
            if q15_data['type'] == 'text' and 'responses' in q15_data:
                self._append_comment_block(story, "Application of Learned Skills", q15_data['responses'], limit=10)
        
        # Additional Demographics
        story.append(Paragraph("Additional Demographics", self.styles['CustomHeading']))
        
        # Job title and industry
        if 'Q18' in analysis['responses']:
            story.append(Paragraph("Job Title and Industry", self.styles['CustomSubHeading']))
            q18_data = analysis['responses']['Q18']
            if q18_data['type'] == 'text' and 'responses' in q18_data:
                # Show unique job titles/industries
                job_titles = [j for j in q18_data['responses'] if j.strip() and j.lower() not in ['na', 'n/a', 'none', '']]
                unique_jobs = list(set(job_titles))[:10]
                for job in unique_jobs:
                    story.append(Paragraph(f"• {sanitize_comment(job)}", self.styles['BulletPoint']))
            elif q18_data['type'] == 'categorical':
                job_table = self.create_vertical_table_from_data(q18_data, 'categorical')
                story.append(job_table)
            story.append(Spacer(1, 12))
        
        # Years of work experience
        if 'Q19' in analysis['responses']:
            story.append(Paragraph("Years of Work Experience", self.styles['CustomSubHeading']))
            experience_table = self.create_vertical_table_from_data(analysis['responses']['Q19'], 'categorical')
            story.append(experience_table)
            story.append(Spacer(1, 12))
        
        # Motivations for completing course
        if 'Q20' in analysis['responses']:
            story.append(Paragraph("Motivations for Completing Course", self.styles['CustomSubHeading']))
            motivation_table = self.create_vertical_table_from_data(analysis['responses']['Q20'], 'categorical')
            story.append(motivation_table)
            story.append(Spacer(1, 12))
        
        # UBC affiliation
        if 'Q22' in analysis['responses']:
            story.append(Paragraph("UBC Affiliation", self.styles['CustomSubHeading']))
            affiliation_table = self.create_vertical_table_from_data(analysis['responses']['Q22'], 'categorical')
            story.append(affiliation_table)
            story.append(Spacer(1, 12))
        
        # Open to providing testimonial
        if 'Q24' in analysis['responses']:
            story.append(Paragraph("Open to Providing Testimonial", self.styles['CustomSubHeading']))
            testimonial_table = self.create_vertical_table_from_data(analysis['responses']['Q24'], 'categorical')
            story.append(testimonial_table)
            story.append(Spacer(1, 12))
        
        
        # Build PDF
        doc.build(story)
        _progress(f"📄 Generated PDF report: {filename}")
        return filepath
    
    def generate_recommendations(self, analysis):
        """Generate actionable recommendations based on analysis"""
        recommendations = []
        
        facilitator_score = self.calculate_satisfaction_score(analysis, 'facilitator')
        course_score = self.calculate_satisfaction_score(analysis, 'course')
        
        # Facilitator recommendations
        if facilitator_score < 60:
            recommendations.append("Consider additional facilitator training or support")
            recommendations.append("Review communication methods and teaching strategies")
        elif facilitator_score >= 80:
            recommendations.append("Maintain current facilitator performance standards")
            recommendations.append("Consider using this facilitator as a mentor for others")
        
        # Course recommendations
        if course_score < 60:
            recommendations.append("Review and update course content and materials")
            recommendations.append("Consider restructuring course delivery methods")
        elif course_score >= 80:
            recommendations.append("Continue current course structure and content")
            recommendations.append("Consider expanding similar course offerings")
        
        # Response volume recommendations
        if analysis['total_responses'] < 5:
            recommendations.append("Implement strategies to increase survey response rates")
            recommendations.append("Consider follow-up surveys or alternative feedback methods")
        
        # Testimonial recommendations
        testimonial_rate = self.calculate_testimonial_rate(analysis)
        if testimonial_rate > 50:
            recommendations.append("Leverage positive student testimonials for marketing")
            recommendations.append("Consider creating case studies from student success stories")
        
        # General recommendations
        recommendations.append("Continue regular feedback collection and analysis")
        recommendations.append("Monitor trends over time to identify improvement patterns")
        
        return recommendations
    
    def analyze_comment_themes(self, comments, theme_type='general'):
        """Analyze comments to extract key themes and patterns"""
        if not comments or len(comments) == 0:
            return []
        
        # Convert to lowercase for analysis
        all_comments = [str(comment).lower().strip() for comment in comments if str(comment).strip()]
        
        if not all_comments:
            return []
        
        # Define theme keywords based on type
        if theme_type == 'strengths':
            theme_keywords = {
                'excellent_instructor': ['excellent', 'great', 'amazing', 'outstanding', 'fantastic', 'wonderful', 'superb', 'exceptional'],
                'clear_communication': ['clear', 'understandable', 'explained well', 'easy to follow', 'well explained', 'crystal clear'],
                'engaging_content': ['engaging', 'interesting', 'fascinating', 'captivating', 'compelling', 'exciting'],
                'practical_application': ['practical', 'real-world', 'hands-on', 'applicable', 'useful', 'relevant'],
                'supportive_environment': ['supportive', 'helpful', 'encouraging', 'patient', 'understanding', 'caring'],
                'well_organized': ['organized', 'structured', 'well-planned', 'logical', 'systematic', 'coherent'],
                'good_materials': ['materials', 'resources', 'content', 'readings', 'slides', 'handouts'],
                'interactive_learning': ['interactive', 'discussion', 'participation', 'collaborative', 'group work']
            }
        else:  # improvement areas
            theme_keywords = {
                'communication_issues': ['unclear', 'confusing', 'hard to understand', 'difficult to follow', 'not clear', 'unclear instructions', 'could be clearer', 'needs clarification'],
                'pacing_concerns': ['too fast', 'too slow', 'pacing', 'speed', 'rushed', 'slow', 'fast', 'more time', 'less time', 'overwhelming'],
                'content_issues': ['boring', 'dry', 'uninteresting', 'not engaging', 'monotonous', 'repetitive', 'could be more', 'needs more', 'lacks'],
                'technical_problems': ['technical issues', 'technology', 'platform', 'connection', 'audio', 'video', 'lag', 'glitch', 'bug', 'problem'],
                'organization_concerns': ['disorganized', 'confusing', 'unclear structure', 'poor organization', 'chaotic', 'better organization', 'structure'],
                'material_quality': ['outdated', 'poor quality', 'insufficient', 'lacking', 'missing', 'inadequate', 'better materials', 'more resources'],
                'interaction_lack': ['no interaction', 'no discussion', 'no participation', 'isolated', 'lonely', 'more interaction', 'more discussion'],
                'feedback_issues': ['no feedback', 'delayed feedback', 'insufficient feedback', 'unclear feedback', 'more feedback', 'better feedback'],
                'instructor_improvement': ['instructor could', 'teacher could', 'professor could', 'better teaching', 'improve teaching', 'more engaging'],
                'course_improvement': ['course could', 'class could', 'better course', 'improve course', 'enhance course', 'more practical']
            }
        
        # Count theme occurrences
        theme_counts = {}
        for theme, keywords in theme_keywords.items():
            count = 0
            for comment in all_comments:
                for keyword in keywords:
                    if keyword in comment:
                        count += 1
                        break  # Count each comment only once per theme
            if count > 0:
                theme_counts[theme] = count
        
        # Sort by frequency and return top themes
        sorted_themes = sorted(theme_counts.items(), key=lambda x: x[1], reverse=True)
        
        # Convert to readable format
        theme_names = {
            'excellent_instructor': 'Excellent Instructor Performance',
            'clear_communication': 'Clear Communication',
            'engaging_content': 'Engaging Content',
            'practical_application': 'Practical Application',
            'supportive_environment': 'Supportive Learning Environment',
            'well_organized': 'Well-Organized Course Structure',
            'good_materials': 'Quality Course Materials',
            'interactive_learning': 'Interactive Learning Experience',
            'communication_issues': 'Communication Clarity Issues',
            'pacing_concerns': 'Course Pacing Concerns',
            'content_issues': 'Content Engagement Issues',
            'technical_problems': 'Technical Issues',
            'organization_concerns': 'Course Organization Issues',
            'material_quality': 'Course Material Quality Issues',
            'interaction_lack': 'Limited Student Interaction',
            'feedback_issues': 'Feedback and Support Issues',
            'instructor_improvement': 'Instructor Teaching Methods',
            'course_improvement': 'Course Content and Structure'
        }
        
        return [(theme_names.get(theme, theme), count) for theme, count in sorted_themes[:5]]
    
    def extract_key_strengths(self, analysis):
        """Extract key strengths from comments and feedback"""
        strengths = []
        
        # Analyze Q11 - Course strengths
        if 'Q11' in analysis['responses']:
            q11_data = analysis['responses']['Q11']
            if q11_data['type'] == 'text' and 'responses' in q11_data:
                comment_themes = self.analyze_comment_themes(q11_data['responses'], 'strengths')
                strengths.extend([theme for theme, count in comment_themes])
        
        # Analyze Q2 - Comments about instructor
        if 'Q2' in analysis['responses']:
            q2_data = analysis['responses']['Q2']
            if q2_data['type'] == 'text' and 'responses' in q2_data:
                comment_themes = self.analyze_comment_themes(q2_data['responses'], 'strengths')
                strengths.extend([theme for theme, count in comment_themes])
        
        # Analyze Q7 - Most helpful parts of course
        if 'Q7' in analysis['responses']:
            q7_data = analysis['responses']['Q7']
            if q7_data['type'] == 'text' and 'responses' in q7_data:
                comment_themes = self.analyze_comment_themes(q7_data['responses'], 'strengths')
                strengths.extend([theme for theme, count in comment_themes])
        
        # Remove duplicates while preserving order
        seen = set()
        unique_strengths = []
        for strength in strengths:
            if strength not in seen:
                seen.add(strength)
                unique_strengths.append(strength)
        
        return unique_strengths[:8]  # Return top 8 strengths
    
    def extract_improvement_areas(self, analysis):
        """Extract key areas that need improvement from comments and feedback"""
        improvements = []
        
        # Analyze Q3 - Comments about instructor (look for improvement themes)
        if 'Q3' in analysis['responses']:
            q3_data = analysis['responses']['Q3']
            if q3_data['type'] == 'text' and 'responses' in q3_data:
                comment_themes = self.analyze_comment_themes(q3_data['responses'], 'improvement')
                improvements.extend([theme for theme, count in comment_themes])
        
        # Analyze Q5 - Comments about course (look for improvement themes)
        if 'Q5' in analysis['responses']:
            q5_data = analysis['responses']['Q5']
            if q5_data['type'] == 'text' and 'responses' in q5_data:
                comment_themes = self.analyze_comment_themes(q5_data['responses'], 'improvement')
                improvements.extend([theme for theme, count in comment_themes])
        
        # Analyze Q12 - Suggestions for course improvement
        if 'Q12' in analysis['responses']:
            q12_data = analysis['responses']['Q12']
            if q12_data['type'] == 'text' and 'responses' in q12_data:
                comment_themes = self.analyze_comment_themes(q12_data['responses'], 'improvement')
                improvements.extend([theme for theme, count in comment_themes])
        
        # Analyze Q13 - Suggestions for instructor improvement
        if 'Q13' in analysis['responses']:
            q13_data = analysis['responses']['Q13']
            if q13_data['type'] == 'text' and 'responses' in q13_data:
                comment_themes = self.analyze_comment_themes(q13_data['responses'], 'improvement')
                improvements.extend([theme for theme, count in comment_themes])
        
        # Analyze Q8 - Less helpful parts that could be improved
        if 'Q8' in analysis['responses']:
            q8_data = analysis['responses']['Q8']
            if q8_data['type'] == 'text' and 'responses' in q8_data:
                comment_themes = self.analyze_comment_themes(q8_data['responses'], 'improvement')
                improvements.extend([theme for theme, count in comment_themes])
        
        # Analyze Q16 - Additional feedback/comments
        if 'Q16' in analysis['responses']:
            q16_data = analysis['responses']['Q16']
            if q16_data['type'] == 'text' and 'responses' in q16_data:
                comment_themes = self.analyze_comment_themes(q16_data['responses'], 'improvement')
                improvements.extend([theme for theme, count in comment_themes])
        
        # Remove duplicates while preserving order
        seen = set()
        unique_improvements = []
        for improvement in improvements:
            if improvement not in seen:
                seen.add(improvement)
                unique_improvements.append(improvement)
        
        return unique_improvements[:8]  # Return top 8 improvement areas
    
    def generate_all_pdf_reports(self):
        """Generate PDF reports for all groups"""
        _progress("🚀 Starting automated PDF report generation...")
        
        # Load and clean data
        self.load_and_clean_data()
        
        # Identify groups
        self.identify_groups()
        
        # Create output directory
        self.create_output_directory()
        
        # Generate PDF reports for each group
        generated_files = []
        for group in self.groups:
            _progress(f"\n📊 Analyzing {group}...")
            analysis = self.analyze_group_data(group)
            if analysis:
                # Check if facilitator teaches multiple courses
                if self.separation_method == 'facilitator' and len(analysis.get('courses', [])) > 1:
                    # Generate separate PDF for each course
                    for course in analysis['courses']:
                        course_analysis = self.analyze_course_specific_data(group, course)
                        if course_analysis:
                            filepath = self.generate_group_pdf(course_analysis)
                            generated_files.append(filepath)
                else:
                    # Generate single PDF for the group
                    filepath = self.generate_group_pdf(analysis)
                    generated_files.append(filepath)
        
        _progress(f"\n✅ Successfully generated {len(generated_files)} PDF reports!")
        _progress(f"📁 Reports saved in: {self.output_dir}/")
        
        return generated_files
    
    def generate_summary_pdf(self):
        """Generate overall summary PDF report"""
        summary_file = os.path.join(self.output_dir, "Overall_Summary_Report.pdf")
        
        doc = SimpleDocTemplate(summary_file, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        story = []
        
        # Title
        title = Paragraph("Overall Survey Analysis Summary", self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Generation date
        date_text = f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        story.append(Paragraph(date_text, self.styles['CustomBody']))
        story.append(Spacer(1, 20))
        
        # Survey Overview
        story.append(Paragraph("Survey Overview", self.styles['CustomHeading']))
        
        # Overview as bullet points
        story.append(Paragraph(f"<b>Total Responses:</b> {len(self.df)}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Separation Method:</b> {self.separation_method.replace('_', ' ').title()}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Unique Groups:</b> {len(self.groups)}", self.styles['BulletPoint']))
        
        # Add relevant metadata based on separation method
        if self.separation_method == 'facilitator':
            if 'CourseTitle' in self.df.columns:
                story.append(Paragraph(f"<b>Courses Covered:</b> {len(self.df['CourseTitle'].dropna().unique())}", self.styles['BulletPoint']))
            if 'CourseNumber' in self.df.columns:
                story.append(Paragraph(f"<b>Course Numbers:</b> {', '.join(sorted(self.df['CourseNumber'].dropna().unique().astype(str)))}", self.styles['BulletPoint']))
            if 'SectionNumber' in self.df.columns:
                story.append(Paragraph(f"<b>Total Sections:</b> {len(self.df['SectionNumber'].dropna().unique())}", self.styles['BulletPoint']))
        elif self.separation_method == 'course_title':
            if 'Instructor' in self.df.columns:
                story.append(Paragraph(f"<b>Unique Instructors:</b> {len(self.df['Instructor'].dropna().unique())}", self.styles['BulletPoint']))
            if 'CourseCode' in self.df.columns:
                story.append(Paragraph(f"<b>Course Codes:</b> {', '.join(sorted(self.df['CourseCode'].dropna().unique().astype(str)))}", self.styles['BulletPoint']))
        elif self.separation_method == 'course_code':
            if 'CourseTitle' in self.df.columns:
                story.append(Paragraph(f"<b>Course Titles:</b> {len(self.df['CourseTitle'].dropna().unique())}", self.styles['BulletPoint']))
            if 'Instructor' in self.df.columns:
                story.append(Paragraph(f"<b>Unique Instructors:</b> {len(self.df['Instructor'].dropna().unique())}", self.styles['BulletPoint']))
        
        story.append(Spacer(1, 20))
        
        # Group Summary
        group_name = self.separation_method.replace('_', ' ').title()
        story.append(Paragraph(f"{group_name} Summary", self.styles['CustomHeading']))
        
        group_data = [[group_name, 'Responses', 'Additional Info']]
        for group in self.groups:
            if self.separation_method == 'facilitator':
                count = len(self.df[self.df['Facilitator'] == group])
                courses = self.df[self.df['Facilitator'] == group]['CourseTitle'].dropna().unique() if 'CourseTitle' in self.df.columns else []
                additional_info = ', '.join(courses) if len(courses) > 0 else 'N/A'
            elif self.separation_method == 'course_title':
                count = len(self.df[self.df['CourseTitle'] == group])
                instructors = self.df[self.df['CourseTitle'] == group]['Instructor'].dropna().unique() if 'Instructor' in self.df.columns else []
                additional_info = ', '.join(instructors) if len(instructors) > 0 else 'N/A'
            elif self.separation_method == 'course_code':
                count = len(self.df[self.df['CourseCode'] == group])
                titles = self.df[self.df['CourseCode'] == group]['CourseTitle'].dropna().unique() if 'CourseTitle' in self.df.columns else []
                additional_info = ', '.join(titles) if len(titles) > 0 else 'N/A'
            else:
                count = 0
                additional_info = 'N/A'
            
            group_data.append([group, str(count), additional_info])
        
        group_table = Table(group_data, colWidths=[2.5*inch, 1*inch, 2*inch])
        group_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black)
        ]))
        
        story.append(group_table)
        story.append(Spacer(1, 20))
        
        # Generated Reports
        story.append(Paragraph("Generated Reports", self.styles['CustomHeading']))
        story.append(Paragraph(f"Individual PDF reports have been generated for each {self.separation_method.replace('_', ' ')}:", self.styles['CustomBody']))
        
        for group in self.groups:
            filename = f"{group.replace(' ', '_').replace(',', '').replace(':', '').replace('/', '_')}_Analysis.pdf"
            story.append(Paragraph(f"• {group} Analysis ({filename})", self.styles['CustomBody']))
        
        # Build PDF
        doc.build(story)
        _progress(f"📄 Generated summary PDF: {summary_file}")
        return summary_file
