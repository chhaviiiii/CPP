#!/usr/bin/env python3
"""
Comprehensive Course Section Analysis System
Analyzes survey data for all courses separated by CourseSectionNumber
Generates organized PDF reports for each course section
Creates a well-structured output folder hierarchy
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
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_JUSTIFY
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


class ComprehensiveCourseSectionAnalysis:
    def __init__(self, csv_files, filter_sections=None):
        """Initialize the system with CSV file paths
        
        Args:
            csv_files: List of CSV file paths or single path
            filter_sections: Optional list of CourseSectionNumber values to filter (e.g., ['0402-002', '0506-002'])
        """
        self.csv_files = csv_files if isinstance(csv_files, list) else [csv_files]
        self.df = None
        self.course_sections = {}  # Will contain course sections organized by course
        self.questions = self.get_question_mapping()
        self.base_output_dir = "course_section_analysis_reports"
        self.filter_sections = filter_sections  # Store filter sections
        
        # PDF styles
        self.styles = getSampleStyleSheet()
        self.setup_custom_styles()
        
    def setup_custom_styles(self):
        """Setup custom styles for PDF generation"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=18,
            spaceAfter=30,
            alignment=TA_LEFT,
            textColor=colors.black
        ))
        
        # Heading style
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading1'],
            fontSize=14,
            spaceAfter=12,
            spaceBefore=12,
            textColor=colors.black,
            fontName='Helvetica-Bold'
        ))
        
        # Sub-heading style
        self.styles.add(ParagraphStyle(
            name='CustomSubHeading',
            parent=self.styles['Heading2'],
            fontSize=12,
            spaceAfter=8,
            spaceBefore=8,
            textColor=colors.grey
        ))
        
        # Body text style
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=6,
            alignment=TA_LEFT,
            textColor=colors.black
        ))
        
        # Bullet point style
        self.styles.add(ParagraphStyle(
            name='BulletPoint',
            parent=self.styles['Normal'],
            fontSize=10,
            spaceAfter=4,
            leftIndent=20,
            bulletText='•'
        ))
        
        # Small text style
        self.styles.add(ParagraphStyle(
            name='SmallText',
            parent=self.styles['Normal'],
            fontSize=8,
            spaceAfter=4,
            textColor=colors.darkgrey
        ))
        
        # Table question text style (8pt for table cells)
        self.styles.add(ParagraphStyle(
            name='TableQuestion',
            parent=self.styles['Normal'],
            fontSize=8,
            spaceAfter=2,
            alignment=TA_LEFT,
            textColor=colors.black
        ))

    def _normalize_key(self, value):
        """Normalize identifiers for robust matching across CSV type/format variations."""
        if pd.isna(value):
            return ''
        return str(value).strip().replace('_', '').replace('-', '').replace(' ', '').lower()
    
    def get_question_mapping(self):
        """Get mapping of question codes to descriptions"""
        return {
            'Q1_1': 'The instructor made it clear what students were expected to learn',
            'Q1_2': 'The instructor communicated the subject matter effectively',
            'Q1_3': 'The instructor helped inspire interest in learning the subject matter',
            'Q1_4': 'Overall, evaluation of student learning was fair',
            'Q1_5': 'The instructor showed concern for student learning',
            'Q1_6': 'Overall, the instructor was effective',
            'Q2': 'Additional comments/feedback related to the course instructor',
            'Q3_1': 'The course description accurately reflected the content of the course',
            'Q3_2': 'The online course modules were easy to follow',
            'Q3_3': 'The course content is applicable to my career or personal goals',
            'Q3_4': 'The course materials increased my knowledge and skills in the subject matter',
            'Q3_5': 'The course was the right level of difficulty',
            'Q3_6': 'The course pace was appropriate',
            'Q3_7': 'Overall, I was satisfied with the course',
            'Q4_1': 'Lectures and presentations',
            'Q4_2': 'Hands-on exercises and labs',
            'Q4_3': 'Reading materials and resources',
            'Q4_4': 'Assignments and projects',
            'Q4_5': 'Discussions and interactions',
            'Q4_6': 'Overall course components',
            'Q5': 'How would you rate the course in terms of level of difficulty?',
            'Q6': 'Please rate the course in terms of weekly workload:',
            'Q7': 'Which parts of the course were most helpful to you?',
            'Q8': 'Which parts of the course did you find less helpful / could be improved?',
            'Q9': 'How did you hear about this course?',
            'Q10': 'If you would like to be contacted by Extended Learning about your experience',
            'Q11': 'Course strengths',
            'Q12': 'What is your current employment status?',
            'Q13': 'How did you fund your tuition?',
            'Q14': 'What is your highest level of education?',
            'Q15': 'Do you have a previous affiliation with UBC?',
            'Q16': 'Additional feedback/comments (for example, what would you tell a friend or colleague about this course)',
            'Q17': 'Would you be open to providing a testimonial about your experience that we could share with future students?',
            'CourseTitle': 'Course Title',
            'CourseSectionNumber': 'Course Section Number',
            'CourseNumber': 'Course Number',
            'SectionNumber': 'Section Number',
            'Instructor': 'Instructor',
            'StartDate': 'Start Date',
            'SectionStart': 'Section Start Date'
        }
    
    def load_and_clean_data(self):
        """Load and clean data from CSV files"""
        _progress("🔄 Loading and cleaning data...")
        
        all_dataframes = []
        
        for csv_file in self.csv_files:
            _progress(f"📂 Loading {csv_file}...")
            df = pd.read_csv(csv_file, dtype=ID_COLUMNS_AS_TEXT)
            all_dataframes.append(df)
        
        # Combine all dataframes
        self.df = pd.concat(all_dataframes, ignore_index=True)
        
        # Remove duplicates based on ResponseId
        initial_count = len(self.df)
        self.df = self.df.drop_duplicates(subset=['ResponseId'], keep='first')
        removed_count = initial_count - len(self.df)
        if removed_count > 0:
            _progress(f"✅ Removed {removed_count} duplicate responses")
        
        # Auto-detect and remove metadata rows
        _progress("🔍 Auto-detecting CSV format...")
        metadata_rows = 0
        for idx, row in self.df.iterrows():
            if pd.isna(row.get('ResponseId')) or str(row.get('ResponseId')).startswith('Response ID'):
                metadata_rows += 1
            else:
                break
        
        if metadata_rows > 0:
            _progress(f"📋 Detected metadata rows: {metadata_rows}, removing...")
            self.df = self.df.iloc[metadata_rows:].reset_index(drop=True)

        # Remove Qualtrics import/metadata rows that can still appear after header cleanup.
        if 'ResponseId' in self.df.columns:
            response_id_series = self.df['ResponseId'].astype(str).str.strip()
            valid_mask = (
                response_id_series.str.startswith('R_') |
                response_id_series.str.startswith('SV_')
            )
            removed_metadata = int((~valid_mask).sum())
            if removed_metadata > 0:
                self.df = self.df[valid_mask].reset_index(drop=True)
                _progress(f"🧹 Removed {removed_metadata} non-response metadata rows")
        
        # Standardize column names
        _progress("🔧 Standardizing column names...")
        column_mapping = {
            'Full Course Code': 'CourseCode',
            'Q1': 'Instructor'  # This contains instructor names
        }
        self.df = self.df.rename(columns=column_mapping)
        
        # Map survey questions
        self.map_survey_questions()
        self.df = scrub_direct_identifiers(self.df)

        _progress(f"✅ Loaded {len(self.df)} total survey responses from {len(self.csv_files)} files")
    
    def map_survey_questions(self):
        """Map survey questions to standard codes"""
        _progress("📝 Mapping survey questions...")
        
        # First, handle the different question formats
        self.handle_different_question_formats()
        
        for col in self.df.columns:
            if self.is_question_column(col):
                # Skip if this column was already mapped in handle_different_question_formats
                if col in ['Q1_1', 'Q1_2', 'Q1_3', 'Q1_4', 'Q1_5', 'Q1_6', 'Q1_7', 'Q2', 'Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6', 'Q4_7', 'Q5', 'Q6', 'Q7', 'Q8', 'Q9', 'Q10', 'Q11', 'Q12', 'Q13', 'Q14', 'Q15', 'Q16', 'Q17', 'Q18', 'Q19', 'Q20', 'Q21', 'Q22', 'Q23', 'Q24', 'Q25', 'Q26']:
                    continue
                mapped_name = self.analyze_and_map_question(col)
                if mapped_name and mapped_name != col:
                    self.df = self.df.rename(columns={col: mapped_name})
                    _progress(f"✅ Mapped question '{col}' → '{mapped_name}'")
    
    def handle_different_question_formats(self):
        """Handle different question formats between CSV files"""
        _progress("🔧 Handling different question formats...")
        
        # Check if we have the CompSci format (Q1, Q2_1, Q2_2, etc.)
        compsci_format = 'Q1' in self.df.columns and 'Q2_1' in self.df.columns
        
        _progress(f"🔍 CompSci format detected: {compsci_format}")
        _progress(f"🔍 Q1 in columns: {'Q1' in self.df.columns}")
        _progress(f"🔍 Q2_1 in columns: {'Q2_1' in self.df.columns}")
        _progress(f"🔍 All Q columns: {[col for col in self.df.columns if col.startswith('Q')][:10]}")
        
        # Also check for CompSci format by looking for Q2_1 pattern
        if not compsci_format and 'Q2_1' in self.df.columns:
            _progress("🔍 Detected CompSci format by Q2_1 pattern")
            compsci_format = True
        
        if compsci_format:
            _progress("📋 Detected CompSci Template format - mapping questions...")
            
            # Map the CompSci template onto the standard section-report schema by
            # meaning. The rename is applied in one step so a column is never
            # renamed twice (e.g. Q12 -> Q7 must not later become Q11).
            mapping = {
                'Q1': 'Instructor',
                'Q2_1': 'Q1_1', 'Q2_2': 'Q1_2', 'Q2_3': 'Q1_3',
                'Q2_4': 'Q1_4', 'Q2_5': 'Q1_5', 'Q2_6': 'Q1_6', 'Q2_7': 'Q1_7',
                'Q3': 'Q2',        # comments about the instructor
                'Q4_1': 'Q3_1', 'Q4_2': 'Q3_2', 'Q4_3': 'Q3_3', 'Q4_4': 'Q3_4',
                'Q4_5': 'Q3_5', 'Q4_6': 'Q3_6', 'Q4_7': 'Q3_7',   # course evaluation
                'Q6_1': 'Q4_1', 'Q6_2': 'Q4_2', 'Q6_3': 'Q4_3',
                'Q6_4': 'Q4_4', 'Q6_5': 'Q4_5',                     # component usefulness
                'Q11': 'Q5',       # difficulty
                'Q12': 'Q7',       # course strengths -> most helpful parts
                'Q13': 'Q8',       # suggested improvements -> less helpful parts
                'Q5': 'Q16',       # additional comments about the course
                'Q17': 'Q12',      # employment status
                'Q21': 'Q14',      # highest education
                'Q22': 'Q15',      # previous UBC affiliation
                'Q24': 'Q17',      # testimonial
            }
            targets = set(mapping.values())
            renames = {}
            for col in self.df.columns:
                if col in mapping:
                    renames[col] = mapping[col]
                elif col.startswith('Q') and col[1:2].isdigit():
                    # CompSci questions with no equivalent are kept aside so they
                    # cannot collide with or be misread as standard questions.
                    renames[col] = f'CS_{col}'
            if 'Instructor' in self.df.columns and 'Q1' in renames:
                self.df = self.df.drop(columns=['Instructor'])
            self.df = self.df.rename(columns=renames)
            self.component_labels = {
                'Q4_1': 'Lecture videos with slides',
                'Q4_2': 'Self-paced slides with transcript',
                'Q4_3': 'Lecture video transcripts',
                'Q4_4': 'Interactive coding and multiple choice',
                'Q4_5': 'Assignments',
            }
            _progress("✅ Mapped CompSci template columns")

        else:
            _progress("📋 Using standard Cyber Surveys format")
    
    def is_question_column(self, col_name):
        """Check if a column looks like a survey question"""
        col_lower = col_name.lower()
        
        # Skip essential columns
        if col_lower in ['course title', 'instructor', 'facilitator', 'course code', 'course number', 'course section number']:
            return False
        
        # Look for question patterns
        question_patterns = [
            col_lower.startswith('q'),  # Q1, Q2_1, etc.
            'question' in col_lower,
            'response' in col_lower,
            'rating' in col_lower,
            'rate' in col_lower,  # Added for "Please rate the usefulness..."
            'evaluation' in col_lower,
            'feedback' in col_lower,
            'comment' in col_lower,
            'useful' in col_lower,  # Added for component usefulness questions
            'component' in col_lower  # Added for course component questions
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
                return 'Q1_1'
            elif any('communicat' in col_lower or 'effect' in col_lower for _ in [1]):
                return 'Q1_2'
            elif any('interest' in col_lower or 'inspire' in col_lower for _ in [1]):
                return 'Q1_3'
            elif any('feedback' in col_lower or 'progress' in col_lower for _ in [1]):
                return 'Q1_4'
            elif any('support' in col_lower or 'concern' in col_lower for _ in [1]):
                return 'Q1_5'
            elif any('journey' in col_lower or 'support' in col_lower for _ in [1]):
                return 'Q1_6'
            elif any('overall' in col_lower or 'effective' in col_lower for _ in [1]):
                return 'Q1_7'
            elif any('comment' in col_lower or 'feedback' in col_lower for _ in [1]):
                return 'Q2'
        
        elif any('course' in col_lower for _ in [1]):
            if any('description' in col_lower or 'reflect' in col_lower for _ in [1]):
                return 'Q3_1'
            elif any('module' in col_lower or 'follow' in col_lower for _ in [1]):
                return 'Q3_2'
            elif any('applicable' in col_lower or 'career' in col_lower for _ in [1]):
                return 'Q3_3'
            elif any('material' in col_lower or 'knowledge' in col_lower for _ in [1]):
                return 'Q3_4'
            elif any('difficulty' in col_lower or 'level' in col_lower for _ in [1]):
                return 'Q3_5'
            elif any('pace' in col_lower or 'appropriate' in col_lower for _ in [1]):
                return 'Q3_6'
            elif any('satisfied' in col_lower or 'overall' in col_lower for _ in [1]):
                return 'Q3_7'
            elif any('comment' in col_lower or 'feedback' in col_lower for _ in [1]):
                return 'Q5'
        
        elif any('useful' in col_lower or 'helpful' in col_lower for _ in [1]):
            # Check for specific component names from the full question text format
            # These columns have format: "Please rate the usefulness... - Component Name"
            if any('interactive live session' in col_lower or ('live' in col_lower and 'session' in col_lower) for _ in [1]):
                return 'Q4_1'
            elif any('podcast' in col_lower or ('recording' in col_lower and 'podcast' in col_lower) for _ in [1]):
                return 'Q4_2'
            elif any('video' in col_lower and 'lecture' not in col_lower and 'presentation' not in col_lower and 'podcast' not in col_lower for _ in [1]):
                return 'Q4_3'
            elif any('reading' in col_lower and 'material' not in col_lower and 'other' not in col_lower for _ in [1]):
                return 'Q4_4'
            elif any('discussion post' in col_lower or ('discussion' in col_lower and 'post' in col_lower) for _ in [1]):
                return 'Q4_5'
            elif any('other' in col_lower and 'specify' in col_lower and 'text' not in col_lower for _ in [1]):
                return 'Q4_6'
            # Also check for Q4_6_TEXT column
            elif any('other' in col_lower and 'specify' in col_lower and 'text' in col_lower for _ in [1]):
                return 'Q4_6_TEXT'
            # Fallback to original logic
            elif any('lecture' in col_lower or 'presentation' in col_lower for _ in [1]):
                return 'Q4_1'
            elif any('exercise' in col_lower or 'lab' in col_lower for _ in [1]):
                return 'Q4_2'
            elif any('reading' in col_lower or 'material' in col_lower for _ in [1]):
                return 'Q4_3'
            elif any('assignment' in col_lower or 'project' in col_lower for _ in [1]):
                return 'Q4_4'
            elif any('discussion' in col_lower or 'interaction' in col_lower for _ in [1]):
                return 'Q4_5'
            elif any('overall' in col_lower or 'component' in col_lower for _ in [1]):
                return 'Q4_6'
        
        elif any('hour' in col_lower or 'week' in col_lower for _ in [1]):
            return 'Q6'
        elif any('most helpful' in col_lower or 'helpful' in col_lower for _ in [1]):
            return 'Q7'
        elif any('less helpful' in col_lower or 'improved' in col_lower for _ in [1]):
            return 'Q8'
        elif any('hear' in col_lower or 'learned' in col_lower for _ in [1]):
            return 'Q9'
        elif any('contact' in col_lower or 'experience' in col_lower for _ in [1]):
            return 'Q10'
        elif any('strength' in col_lower for _ in [1]):
            return 'Q11'
        elif any('improvement' in col_lower and 'course' in col_lower for _ in [1]):
            return 'Q12'
        elif any('improvement' in col_lower and 'instructor' in col_lower for _ in [1]):
            return 'Q13'
        elif any('application' in col_lower or 'skill' in col_lower for _ in [1]):
            return 'Q14'
        elif any('employment' in col_lower or 'status' in col_lower for _ in [1]):
            return 'Q15'
        elif any('comment' in col_lower or 'feedback' in col_lower for _ in [1]):
            return 'Q16'
        elif any('experience' in col_lower and 'year' in col_lower for _ in [1]):
            return 'Q17'
        
        return None
    
    def identify_course_sections(self):
        """Identify all unique course sections across all courses"""
        _progress("🔍 Identifying all course sections...")
        
        if self.filter_sections:
            _progress(f"🔍 Filtering for specific sections: {', '.join(self.filter_sections)}")
        
        # Get all unique course-section combinations using normalized keys so numeric/string
        # variations (e.g., 476 vs "0476") still map to the same section.
        working_df = self.df.copy()
        # Keep only rows with usable course identifiers.
        required_cols = ['CourseNumber', 'CourseTitle', 'CourseSectionNumber']
        working_df = working_df.dropna(subset=required_cols)
        for c in required_cols:
            working_df = working_df[working_df[c].astype(str).str.strip() != '']

        working_df['__course_num_key'] = working_df['CourseNumber'].apply(self._normalize_key)
        working_df['__section_key'] = working_df['CourseSectionNumber'].apply(self._normalize_key)
        working_df['__course_title_label'] = working_df['CourseTitle'].astype(str).str.strip()
        working_df['__course_num_label'] = working_df['CourseNumber'].astype(str).str.strip()
        working_df['__section_label'] = working_df['CourseSectionNumber'].astype(str).str.strip()

        # One report per course number + section. Responses are selected by these
        # two keys, so grouping by title as well would give a section with two
        # title spellings two reports that each contain all of its responses.
        def most_common(series):
            counts = series.value_counts()
            return counts.index[0] if len(counts) else ''

        course_section_combinations = working_df.groupby(
            ['__course_num_key', '__section_key'],
            dropna=False
        ).agg(
            CourseNumberLabel=('__course_num_label', 'first'),
            SectionLabel=('__section_label', 'first'),
            TitleLabel=('__course_title_label', most_common),
            ResponseCount=('__section_label', 'size'),
        ).reset_index()

        # Organize by course
        for _, row in course_section_combinations.iterrows():
            course_number = str(row['CourseNumberLabel'])
            course_title = str(row['TitleLabel'])
            section_number = str(row['SectionLabel'])
            course_key_value = row['__course_num_key']
            section_key_value = row['__section_key']
            response_count = row['ResponseCount']
            
            # Filter by specific sections if filter is provided
            if self.filter_sections:
                # Check if section_number matches any of the filter sections
                # Handle both exact matches and variations (e.g., '0402-002' or '0402 - 002')
                section_match = False
                for filter_section in self.filter_sections:
                    # First try exact match (case-insensitive, strip whitespace)
                    if section_number.strip().lower() == filter_section.strip().lower():
                        section_match = True
                        break
                    
                    # Normalize both for comparison (remove spaces, handle dashes/hyphens)
                    normalized_filter = self._normalize_key(filter_section)
                    normalized_section = self._normalize_key(section_number)
                    
                    # Check if normalized versions match
                    if normalized_filter == normalized_section:
                        section_match = True
                        break
                    
                    # Also check if one contains the other (for partial matches)
                    if normalized_filter in normalized_section or normalized_section in normalized_filter:
                        section_match = True
                        break
                
                if not section_match:
                    continue  # Skip this section if it doesn't match the filter
            
            # Create course key
            course_key = f"{course_number}_{course_title}"
            
            if course_key not in self.course_sections:
                self.course_sections[course_key] = {
                    'course_number': course_number,
                    'course_title': course_title,
                    'course_key': course_key_value,
                    'sections': {}
                }
            
            # Add section info
            self.course_sections[course_key]['sections'][section_number] = {
                'section_number': section_number,
                'section_key': section_key_value,
                'response_count': response_count
            }
        
        # Print summary
        total_courses = len(self.course_sections)
        total_sections = sum(len(course['sections']) for course in self.course_sections.values())
        
        _progress(f"📋 Found {total_courses} unique courses with {total_sections} total sections:")
        
        for course_key, course_info in self.course_sections.items():
            _progress(f"\n📚 {course_info['course_number']} - {course_info['course_title']}")
            for section_num, section_info in course_info['sections'].items():
                _progress(f"   Section {section_num}: {section_info['response_count']} responses")
    
    def analyze_section_data(self, course_number, course_title, section_number, course_key=None, section_key=None):
        """Analyze data for a specific course section"""
        # Filter data for this specific course section using normalized keys.
        normalized_course = course_key if course_key is not None else self._normalize_key(course_number)
        normalized_section = section_key if section_key is not None else self._normalize_key(section_number)
        section_data = self.df[
            (self.df['CourseNumber'].apply(self._normalize_key) == normalized_course) &
            (self.df['CourseSectionNumber'].apply(self._normalize_key) == normalized_section)
        ]
        
        if len(section_data) == 0:
            return None
        
        # Debug: Check what questions are available
        available_questions = [col for col in section_data.columns if col.startswith('Q')]
        _progress(f"   🔍 Available questions for {course_number} section {section_number}: {len(available_questions)}")
        _progress(f"   📝 Sample questions: {available_questions[:5]}")
        
        # Check if we have any survey responses
        has_responses = False
        for col in available_questions:
            if col in section_data.columns:
                responses = section_data[col].dropna()
                if len(responses) > 0:
                    has_responses = True
                    _progress(f"   ✅ Found {len(responses)} responses in {col}")
                    break
        
        if not has_responses:
            _progress(f"   ❌ No survey responses found for {course_number} section {section_number}")
            return None
        
        # Handle instructors safely
        instructors = []
        if 'Instructor' in section_data.columns:
            try:
                instructor_series = section_data['Instructor'].dropna()
                if len(instructor_series) > 0:
                    instructors = list(instructor_series.unique())
            except:
                instructors = []
        
        # Handle start dates safely
        start_dates = []
        if 'SectionStart' in section_data.columns:
            try:
                date_series = section_data['SectionStart'].dropna()
                if len(date_series) > 0:
                    start_dates = list(date_series.unique())
            except:
                start_dates = []
        
        analysis = {
            'course_number': course_number,
            'course_title': course_title,
            'section_number': section_number,
            'total_responses': len(section_data),
            'instructors': instructors,
            'start_dates': start_dates,
            'responses': {}
        }
        
        # Analyze each question
        for q_code, q_desc in self.questions.items():
            if q_code in section_data.columns:
                responses = section_data[q_code].dropna()
                
                if len(responses) > 0:
                    # Check for corresponding TEXT column (e.g., Q4_6_TEXT, Q5_10_TEXT, etc.)
                    text_column = f"{q_code}_TEXT"
                    if text_column in section_data.columns:
                        text_responses = section_data[text_column].dropna()
                        if len(text_responses) > 0:
                            # Store text responses separately
                            analysis['responses'][text_column] = {
                                'question': f"{q_desc} - Text",
                                'type': 'text',
                                'count': len(text_responses),
                                'responses': text_responses.tolist()
                            }
                    # Categorical/text questions
                    # Treat these as open-ended text questions across survey variants
                    if q_code in ['Q2', 'Q7', 'Q8', 'Q10', 'Q11', 'Q16']:  # Text questions
                        analysis['responses'][q_code] = {
                            'question': q_desc,
                            'type': 'text',
                            'count': len(responses),
                            'responses': responses.tolist()
                        }
                    else:  # Categorical questions (Q9, Q12, Q13, Q14, Q15, etc.)
                        # For Q9, handle multi-select responses (comma-separated)
                        if q_code == 'Q9':
                            # Split comma-separated values and count each
                            all_values = []
                            for resp in responses:
                                if pd.notna(resp) and str(resp).strip():
                                    # Split by comma and clean each value
                                    values = [v.strip() for v in str(resp).split(',') if v.strip()]
                                    all_values.extend(values)
                            response_counts = Counter(all_values)
                            total_responses = len(all_values) if all_values else len(responses)
                        else:
                            response_counts = Counter(responses)
                            total_responses = len(responses)
                        
                        analysis['responses'][q_code] = {
                            'question': q_desc,
                            'type': 'categorical',
                            'count': total_responses,
                            'distribution': dict(response_counts),
                            'percentages': {k: (v/total_responses)*100 for k, v in response_counts.items()} if total_responses > 0 else {},
                            'most_common': response_counts.most_common(10)  # Show more for demographics
                        }
        
        return analysis
    
    def get_course_category(self, course_title):
        """Determine if course is AI or Cyber based on title"""
        course_lower = course_title.lower()
        
        # Keywords to identify course types
        ai_keywords = ['ai', 'artificial intelligence', 'machine learning', 'data science']
        cyber_keywords = ['cyber', 'security', 'hacking', 'ethical hacking', 'defending']
        
        # Check if it's a Cyber course (prioritize Cyber over AI)
        is_cyber = any(keyword in course_lower for keyword in cyber_keywords)
        is_ai = any(keyword in course_lower for keyword in ai_keywords)
        
        if is_cyber:
            return 'Cyber'
        elif is_ai:
            return 'AI'
        else:
            return 'Other'
    
    def create_organized_directory_structure(self):
        """Create organized directory structure for output"""
        # Create base directory
        if not os.path.exists(self.base_output_dir):
            os.makedirs(self.base_output_dir)
            _progress(f"📁 Created base output directory: {self.base_output_dir}")
        
        # Create category folders
        ai_dir = os.path.join(self.base_output_dir, "AI_Courses")
        cyber_dir = os.path.join(self.base_output_dir, "Cyber_Courses")
        other_dir = os.path.join(self.base_output_dir, "Other_Courses")
        
        for cat_dir in [ai_dir, cyber_dir, other_dir]:
            if not os.path.exists(cat_dir):
                os.makedirs(cat_dir)
        
        # Create subdirectories for each course in appropriate category folder
        for course_key, course_info in self.course_sections.items():
            category = self.get_course_category(course_info['course_title'])
            
            if category == 'AI':
                category_dir = ai_dir
            elif category == 'Cyber':
                category_dir = cyber_dir
            else:
                category_dir = other_dir
            
            course_number = self.sanitize_filename(course_info['course_number'])
            course_title = self.sanitize_filename(course_info['course_title'])
            course_dir = os.path.join(category_dir, f"{course_number}_{course_title}")
            if not os.path.exists(course_dir):
                os.makedirs(course_dir)
                _progress(f"📁 Created course directory: {course_dir}")
    
    def sanitize_filename(self, filename):
        """Return a bounded filename component with no path semantics."""
        cleaned = re.sub(r'[^A-Za-z0-9._ -]+', '_', str(filename))
        cleaned = cleaned.strip(' ._-')
        return (cleaned or 'unknown')[:80]
    
    def create_descriptive_filename(self, analysis):
        """Create a descriptive filename: CourseNumber_Section - Course Title - StartDate"""
        # Start with course number and section
        course_number = self.sanitize_filename(analysis['course_number'])
        section_number = self.sanitize_filename(analysis['section_number'])
        course_section = f"{course_number}_Section_{section_number}"
        
        # Add course title (shortened and sanitized)
        course_title = self.sanitize_filename(analysis['course_title'])
        if len(course_title) > 50:
            course_title = course_title[:47] + "..."
        
        # Add start date if available
        if analysis.get('start_dates'):
            start_date = analysis['start_dates'][0]
            if isinstance(start_date, str) and len(start_date) >= 10:
                date_str = self.sanitize_filename(start_date[:10].replace('-', ''))
            else:
                date_str = datetime.now().strftime('%Y%m%d')
        else:
            date_str = datetime.now().strftime('%Y%m%d')
        
        filename = f"{course_section} - {course_title} - {date_str}.pdf"
        return filename

    def _append_comment_block(self, story, heading, comments, style='BulletPoint', limit=None):
        items = comments if limit is None else comments[:limit]
        valid = [
            c for c in items
            if c and str(c).strip() and not str(c).strip().isdigit()
            and str(c).lower() not in ['na', 'n/a', 'none', '']
        ]
        if not valid:
            return False
        story.append(Paragraph(heading, self.styles['CustomHeading'] if style == 'heading' else self.styles['CustomSubHeading']))
        for comment in valid:
            story.append(Paragraph(f"{sanitize_comment(comment)}", self.styles['CustomBody']))
        story.append(Spacer(1, 12))
        return True

    def _append_suppression(self, story, n):
        story.append(Paragraph("Privacy suppression", self.styles['CustomHeading']))
        story.append(Paragraph(suppression_notice(n), self.styles['CustomBody']))
        story.append(Spacer(1, 20))

    def generate_executive_summary(self, analysis):
        """Build the executive summary from fixed rules on the rating counts.

        No AI is involved: each line is a template filled with percentages, using
        thresholds of 80% / 60% positive and 10 / 5 responses. Comments are not read.
        """
        summary_points = []
        
        # Calculate overall satisfaction metrics
        instructor_satisfaction = self.calculate_satisfaction_score(analysis, 'instructor')
        course_satisfaction = self.calculate_satisfaction_score(analysis, 'course')
        
        # Overall performance assessment
        if instructor_satisfaction >= 80:
            summary_points.append(f"<b>Excellent Instructor Performance:</b> {instructor_satisfaction:.1f}% positive rating")
        elif instructor_satisfaction >= 60:
            summary_points.append(f"<b>Good Instructor Performance:</b> {instructor_satisfaction:.1f}% positive rating")
        else:
            summary_points.append(f"<b>Instructor Performance:</b> {instructor_satisfaction:.1f}% positive rating")
        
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
        
        return summary_points
    
    def calculate_satisfaction_score(self, analysis, category):
        """Calculate overall satisfaction score for instructor or course"""
        if category == 'instructor':
            questions = ['Q1_1', 'Q1_2', 'Q1_3', 'Q1_4', 'Q1_5', 'Q1_6']
        elif category == 'course':
            questions = ['Q3_1', 'Q3_2', 'Q3_3', 'Q3_4', 'Q3_5', 'Q3_6', 'Q3_7']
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
    
    def identify_positive_highlights(self, analysis):
        """Identify positive highlights from survey responses"""
        highlights = []
        
        # Check for high satisfaction in instructor questions
        instructor_questions = ['Q1_1', 'Q1_2', 'Q1_3', 'Q1_4', 'Q1_5', 'Q1_6']
        positive_count = 0
        total_questions = 0
        
        for q_code in instructor_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    positive_responses = ['Strongly Agree', 'Agree']
                    pos_count = sum(data['distribution'].get(resp, 0) for resp in positive_responses)
                    if data['count'] > 0 and (pos_count / data['count']) > 0.7:  # More than 70% positive
                        positive_count += 1
                    total_questions += 1
        
        if total_questions > 0 and (positive_count / total_questions) > 0.6:
            highlights.append("Strong instructor performance")
        
        # Check for high usefulness ratings
        usefulness_questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5']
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
    
    def generate_component_insights(self, analysis):
        """Generate insights about course components based on available data"""
        insights = []
        
        # Check for component data availability
        component_questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6']
        available_components = []
        total_responses = 0
        
        for q_code in component_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical' and data['count'] > 0:
                    available_components.append(q_code)
                    total_responses += data['count']
        
        if not available_components:
            insights.append("<b>Limited Component Data:</b> No course component ratings available for analysis")
            return insights
        
        # Calculate response rate
        response_rate = (total_responses / len(available_components)) / analysis['total_responses'] * 100 if analysis['total_responses'] > 0 else 0
        
        if response_rate < 30:
            insights.append(f"<b>Low Response Rate:</b> Only {response_rate:.1f}% of students provided component ratings")
        elif response_rate < 60:
            insights.append(f"<b>Moderate Response Rate:</b> {response_rate:.1f}% of students provided component ratings")
        else:
            insights.append(f"<b>Good Response Rate:</b> {response_rate:.1f}% of students provided component ratings")
        
        # Analyze component usefulness
        high_usefulness_components = []
        low_usefulness_components = []
        
        for q_code in available_components:
            data = analysis['responses'][q_code]
            if data['type'] == 'categorical':
                distribution = data['distribution']
                total = data['count']
                
                # Calculate high usefulness percentage
                high_useful = distribution.get('Very useful', 0) + distribution.get('Extremely useful', 0)
                low_useful = (distribution.get('Not very useful', 0)
                              + distribution.get('Not useful at all', 0)
                              + distribution.get('Not at all useful', 0))
                
                high_percentage = (high_useful / total * 100) if total > 0 else 0
                low_percentage = (low_useful / total * 100) if total > 0 else 0
                
                component_name = data['question'].split(':')[-1].strip() if ':' in data['question'] else data['question']
                
                if high_percentage >= 60:
                    high_usefulness_components.append(f"{component_name} ({high_percentage:.0f}% high rating)")
                elif low_percentage >= 40:
                    low_usefulness_components.append(f"{component_name} ({low_percentage:.0f}% low rating)")
        
        if high_usefulness_components:
            insights.append(f"<b>Highly Valued Components:</b> {', '.join(high_usefulness_components[:3])}")
        
        if low_usefulness_components:
            insights.append(f"<b>Areas for Improvement:</b> {', '.join(low_usefulness_components[:3])}")
        
        # Overall component satisfaction
        if available_components:
            total_high_ratings = 0
            total_responses = 0
            
            for q_code in available_components:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    distribution = data['distribution']
                    total = data['count']
                    high_useful = distribution.get('Very useful', 0) + distribution.get('Extremely useful', 0)
                    total_high_ratings += high_useful
                    total_responses += total
            
            if total_responses > 0:
                overall_satisfaction = (total_high_ratings / total_responses) * 100
                if overall_satisfaction >= 70:
                    insights.append(f"<b>Strong Component Satisfaction:</b> {overall_satisfaction:.0f}% of ratings are positive")
                elif overall_satisfaction >= 50:
                    insights.append(f"<b>Moderate Component Satisfaction:</b> {overall_satisfaction:.0f}% of ratings are positive")
                else:
                    insights.append(f"<b>Component Improvement Needed:</b> Only {overall_satisfaction:.0f}% of ratings are positive")
        
        return insights
    
    def generate_section_pdf(self, analysis):
        """Generate PDF report for a specific course section"""
        apply_disclosure_controls(
            analysis,
            demographic_codes={'Q9', 'Q12', 'Q13', 'Q14', 'Q15', 'Q17'},
        )
        # Determine category and create appropriate directory structure
        category = self.get_course_category(analysis['course_title'])
        
        if category == 'AI':
            category_dir = os.path.join(self.base_output_dir, "AI_Courses")
        elif category == 'Cyber':
            category_dir = os.path.join(self.base_output_dir, "Cyber_Courses")
        else:
            category_dir = os.path.join(self.base_output_dir, "Other_Courses")
        
        # Create category directory if it doesn't exist
        if not os.path.exists(category_dir):
            os.makedirs(category_dir)
        
        # Create course-specific directory within category
        course_number = self.sanitize_filename(analysis['course_number'])
        course_title = self.sanitize_filename(analysis['course_title'])
        course_dir = os.path.join(category_dir, f"{course_number}_{course_title}")
        if not os.path.exists(course_dir):
            os.makedirs(course_dir)
        
        filename = self.create_descriptive_filename(analysis)
        filepath = os.path.join(course_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        story = []
        
        # Title
        title_text = f"{analysis['course_title']} - Section {analysis['section_number']} - Course Analysis"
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
        
        # Section Overview
        story.append(Paragraph("Section Overview", self.styles['CustomHeading']))
        
        # Overview as bullet points
        story.append(Paragraph(f"<b>Course Number:</b> {analysis['course_number']}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Course Title:</b> {analysis['course_title']}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Section Number:</b> {analysis['section_number']}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Total Responses:</b> {analysis['total_responses']}", self.styles['BulletPoint']))
        
        if analysis.get('instructors'):
            story.append(Paragraph(f"<b>Instructors:</b> {_join_labels(analysis['instructors'])}", self.styles['BulletPoint']))
        
        if analysis.get('start_dates'):
            story.append(Paragraph(f"<b>Start Dates:</b> {_join_labels(analysis['start_dates'])}", self.styles['BulletPoint']))
        
        story.append(Spacer(1, 20))
        
        # Instructor Performance Analysis
        story.append(Paragraph("Instructor Performance Analysis", self.styles['CustomHeading']))
        instructor_table = self.create_likert_horizontal_table(analysis, 'instructor', 'Instructor Performance')
        story.append(instructor_table)
        story.append(Spacer(1, 20))
        
        suppress_disaggregates = below_threshold(analysis['total_responses'])

        # Comments About Instructor
        if suppress_disaggregates:
            self._append_suppression(story, analysis['total_responses'])
        elif 'Q2' in analysis['responses']:
            story.append(Paragraph("Comments About Instructor", self.styles['CustomHeading']))
            comments = analysis['responses']['Q2']['responses']
            for comment in comments[:5]:
                if comment and str(comment).strip():
                    story.append(Paragraph(f'"{sanitize_comment(comment)}"', self.styles['BulletPoint']))
            story.append(Spacer(1, 20))

        # Course Evaluation Analysis
        story.append(Paragraph("Course Evaluation Analysis", self.styles['CustomHeading']))
        course_table = self.create_likert_horizontal_table(analysis, 'course', 'Course Evaluation')
        story.append(course_table)
        story.append(Spacer(1, 20))
        
        if not suppress_disaggregates:
            # Comments About Course
            story.append(Paragraph("Comments About Course", self.styles['CustomHeading']))

            # Q7 - Which parts of the course were most helpful to you?
            if 'Q7' in analysis['responses']:
                story.append(Paragraph("Q7. Which parts of the course were most helpful to you?", self.styles['CustomSubHeading']))
                q7_data = analysis['responses']['Q7']
                if q7_data.get('privacy_suppressed'):
                    story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))

                if q7_data['type'] == 'text' and 'responses' in q7_data:
                    comments = [c for c in q7_data['responses'] if c and str(c).strip() and not str(c).strip().isdigit()]
                    for comment in comments:
                        story.append(Paragraph(f"{sanitize_comment(comment)}", self.styles['CustomBody']))
                elif q7_data['type'] == 'categorical' and 'most_common' in q7_data:
                    for response, count in q7_data['most_common']:
                        if response and str(response).strip() and str(response).lower() not in ['na', 'n/a', 'none', ''] and not str(response).strip().isdigit():
                            story.append(Paragraph(f"{sanitize_comment(response)}", self.styles['CustomBody']))

                story.append(Spacer(1, 12))

            # Q8 - Which parts of the course did you find less helpful / could be improved?
            if 'Q8' in analysis['responses']:
                story.append(Paragraph("Q8. Which parts of the course did you find less helpful / could be improved?", self.styles['CustomSubHeading']))
                q8_data = analysis['responses']['Q8']
                if q8_data.get('privacy_suppressed'):
                    story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))

                if q8_data['type'] == 'text' and 'responses' in q8_data:
                    comments = [c for c in q8_data['responses'] if c and str(c).strip() and not str(c).strip().isdigit()]
                    for comment in comments:
                        story.append(Paragraph(f"{sanitize_comment(comment)}", self.styles['CustomBody']))
                elif q8_data['type'] == 'categorical' and 'most_common' in q8_data:
                    for response, count in q8_data['most_common']:
                        if response and str(response).strip() and str(response).lower() not in ['na', 'n/a', 'none', ''] and not str(response).strip().isdigit():
                            story.append(Paragraph(f"{sanitize_comment(response)}", self.styles['CustomBody']))

                story.append(Spacer(1, 12))

            story.append(Spacer(1, 20))

            # Demographics and Course Information
            story.append(Paragraph("Course Information and Demographics", self.styles['CustomHeading']))
        
        if not suppress_disaggregates and 'Q9' in analysis['responses']:
            story.append(Paragraph("Q9. How did you hear about this course? (Please check all that apply.)", self.styles['CustomSubHeading']))
            q9_data = analysis['responses']['Q9']
            if q9_data.get('privacy_suppressed'):
                story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))
            
            # List all possible options
            q9_options = [
                'UBC Extended Learning website',
                'Email',
                'Facebook',
                'Instagram',
                'LinkedIn',
                'Industry event',
                'Online search',
                'Word of mouth recommendation',
                'UBCevents',
                'Other, please specify'
            ]
            
            if q9_data['type'] == 'categorical' and 'distribution' in q9_data:
                dist = q9_data['distribution']
                for option in q9_options:
                    count = dist.get(option, 0)
                    if count > 0:
                        story.append(Paragraph(f"{option}: {count} response(s)", self.styles['BulletPoint']))
                # Also list answers outside the expected option set (e.g. a Yes/No variant of the question).
                for option, count in dist.items():
                    if option not in q9_options and str(option).strip() and count > 0:
                        story.append(Paragraph(f"{xml_escape(str(option))}: {count} response(s)", self.styles['BulletPoint']))
            
            # Check for Q9_20_TEXT (Other specify)
            if 'Q9_20_TEXT' in analysis.get('responses', {}):
                other_text = analysis['responses']['Q9_20_TEXT']
                if other_text.get('type') == 'text' and 'responses' in other_text:
                    other_responses = [r for r in other_text['responses'] if r and str(r).strip()]
                    for resp in other_responses:
                        story.append(Paragraph(f"<b>Other, please specify:</b> {sanitize_comment(resp)}", self.styles['BulletPoint']))
            
            story.append(Spacer(1, 12))
        
        # Q10 - Contact opt-in count only; never include email addresses in reports.
        if not suppress_disaggregates and 'Q10' in analysis['responses']:
            story.append(Paragraph("Q10. If you would like to be contacted by Extended Learning about your experience in this course, please leave your email here:", self.styles['CustomSubHeading']))
            q10_data = analysis['responses']['Q10']
            if q10_data.get('privacy_suppressed'):
                story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))

            if q10_data['type'] == 'text' and 'responses' in q10_data:
                provided = 0
                for value in q10_data['responses']:
                    text = str(value).strip().lower()
                    if text and text not in ('na', 'n/a', 'none', '') and (
                        'provided' in text or 'redacted-email' in text or '@' in text
                    ):
                        provided += 1
                if provided:
                    story.append(Paragraph(
                        f"<b>Number of respondents who provided contact information:</b> {provided}",
                        self.styles['CustomBody']
                    ))
                else:
                    story.append(Paragraph("No contact information provided", self.styles['CustomBody']))

            story.append(Spacer(1, 12))

        # Q12 - Employment status
        if not suppress_disaggregates and 'Q12' in analysis['responses']:
            story.append(Paragraph("Q12. What is your current employment status?", self.styles['CustomSubHeading']))
            q12_data = analysis['responses']['Q12']
            if q12_data.get('privacy_suppressed'):
                story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))
            
            q12_options = [
                'Working full-time',
                'Working part-time',
                'Self-employed',
                'Unemployed',
                'Other, please specify'
            ]
            
            if q12_data['type'] == 'categorical' and 'distribution' in q12_data:
                dist = q12_data['distribution']
                for option in q12_options:
                    count = dist.get(option, 0)
                    if count > 0:
                        story.append(Paragraph(f"{option}: {count} response(s)", self.styles['BulletPoint']))
                # Also list answers outside the expected option set (e.g. a Yes/No variant of the question).
                for option, count in dist.items():
                    if option not in q12_options and str(option).strip() and count > 0:
                        story.append(Paragraph(f"{xml_escape(str(option))}: {count} response(s)", self.styles['BulletPoint']))
            
            # Check for Q12_5_TEXT (Other specify)
            if 'Q12_5_TEXT' in analysis.get('responses', {}):
                other_text = analysis['responses']['Q12_5_TEXT']
                if other_text.get('type') == 'text' and 'responses' in other_text:
                    other_responses = [r for r in other_text['responses'] if r and str(r).strip()]
                    for resp in other_responses:
                        story.append(Paragraph(f"<b>Other, please specify:</b> {sanitize_comment(resp)}", self.styles['BulletPoint']))
            
            story.append(Spacer(1, 12))
        
        if not suppress_disaggregates and 'Q13' in analysis['responses']:
            story.append(Paragraph("Q13. How did you fund your tuition?", self.styles['CustomSubHeading']))
            q13_data = analysis['responses']['Q13']
            if q13_data.get('privacy_suppressed'):
                story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))
            
            q13_options = [
                'Employer-funded',
                'Self-funded',
                'A combination of employer and/or self-funded',
                'Other, please specify'
            ]
            
            if q13_data['type'] == 'categorical' and 'distribution' in q13_data:
                dist = q13_data['distribution']
                for option in q13_options:
                    count = dist.get(option, 0)
                    if count > 0:
                        story.append(Paragraph(f"{option}: {count} response(s)", self.styles['BulletPoint']))
                # Also list answers outside the expected option set (e.g. a Yes/No variant of the question).
                for option, count in dist.items():
                    if option not in q13_options and str(option).strip() and count > 0:
                        story.append(Paragraph(f"{xml_escape(str(option))}: {count} response(s)", self.styles['BulletPoint']))
            
            # Check for Q13_4_TEXT (Other specify)
            if 'Q13_4_TEXT' in analysis.get('responses', {}):
                other_text = analysis['responses']['Q13_4_TEXT']
                if other_text.get('type') == 'text' and 'responses' in other_text:
                    other_responses = [r for r in other_text['responses'] if r and str(r).strip()]
                    for resp in other_responses:
                        story.append(Paragraph(f"<b>Other, please specify:</b> {sanitize_comment(resp)}", self.styles['BulletPoint']))
            
            story.append(Spacer(1, 12))
        
        if not suppress_disaggregates and 'Q14' in analysis['responses']:
            story.append(Paragraph("Q14. What is your highest level of education?", self.styles['CustomSubHeading']))
            q14_data = analysis['responses']['Q14']
            if q14_data.get('privacy_suppressed'):
                story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))
            
            q14_options = [
                'High School Graduate',
                'Licensed trade',
                'College certificate, diploma or associate degree',
                'Bachelor Degree',
                'Graduate-level Certificate or Diploma',
                "Master's Degree",
                'Professional Degree (e.g., Doctor of Medicine, Pharmacy, Law)',
                'PhD',
                'Other, please specify'
            ]
            
            if q14_data['type'] == 'categorical' and 'distribution' in q14_data:
                dist = q14_data['distribution']
                for option in q14_options:
                    count = dist.get(option, 0)
                    if count > 0:
                        story.append(Paragraph(f"{option}: {count} response(s)", self.styles['BulletPoint']))
                # Also list answers outside the expected option set (e.g. a Yes/No variant of the question).
                for option, count in dist.items():
                    if option not in q14_options and str(option).strip() and count > 0:
                        story.append(Paragraph(f"{xml_escape(str(option))}: {count} response(s)", self.styles['BulletPoint']))
            
            # Check for Q14_9_TEXT (Other specify)
            if 'Q14_9_TEXT' in analysis.get('responses', {}):
                other_text = analysis['responses']['Q14_9_TEXT']
                if other_text.get('type') == 'text' and 'responses' in other_text:
                    other_responses = [r for r in other_text['responses'] if r and str(r).strip()]
                    for resp in other_responses:
                        story.append(Paragraph(f"<b>Other, please specify:</b> {sanitize_comment(resp)}", self.styles['BulletPoint']))
            
            story.append(Spacer(1, 12))
        
        if not suppress_disaggregates and 'Q15' in analysis['responses']:
            story.append(Paragraph("Q15. Do you have a previous affiliation with UBC, if so, which of the following groups are you a part of (select all that apply)?", self.styles['CustomSubHeading']))
            q15_data = analysis['responses']['Q15']
            if q15_data.get('privacy_suppressed'):
                story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))
            
            q15_options = [
                'Current UBC degree student',
                'UBC alumni',
                'Have taken other UBC Extended Learning courses',
                'UBC staff',
                'UBC faculty',
                'Other, please specify'
            ]
            
            if q15_data['type'] == 'categorical' and 'distribution' in q15_data:
                dist = q15_data['distribution']
                for option in q15_options:
                    count = dist.get(option, 0)
                    if count > 0:
                        story.append(Paragraph(f"{option}: {count} response(s)", self.styles['BulletPoint']))
                # Also list answers outside the expected option set (e.g. a Yes/No variant of the question).
                for option, count in dist.items():
                    if option not in q15_options and str(option).strip() and count > 0:
                        story.append(Paragraph(f"{xml_escape(str(option))}: {count} response(s)", self.styles['BulletPoint']))
            
            # Check for Q15_6_TEXT (Other specify)
            if 'Q15_6_TEXT' in analysis.get('responses', {}):
                other_text = analysis['responses']['Q15_6_TEXT']
                if other_text.get('type') == 'text' and 'responses' in other_text:
                    other_responses = [r for r in other_text['responses'] if r and str(r).strip()]
                    for resp in other_responses:
                        story.append(Paragraph(f"<b>Other, please specify:</b> {sanitize_comment(resp)}", self.styles['BulletPoint']))
            
            story.append(Spacer(1, 12))
        
        if not suppress_disaggregates and 'Q16' in analysis['responses']:
            story.append(Paragraph("Q16. Additional feedback/comments (for example, what would you tell a friend or colleague about this course).", self.styles['CustomSubHeading']))
            q16_data = analysis['responses']['Q16']
            if q16_data.get('privacy_suppressed'):
                story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))
            
            # Employment status keywords to filter out
            employment_keywords = [
                'working full-time', 'working part-time', 'self-employed', 'unemployed',
                'full-time', 'part-time', 'employed', 'employment'
            ]
            
            if q16_data['type'] == 'text' and 'responses' in q16_data:
                comments = [c for c in q16_data['responses'] if c and c.strip() and not c.strip().isdigit()]
                # Filter out employment status responses
                filtered_comments = []
                for comment in comments:
                    comment_lower = str(comment).lower()
                    # Skip if it's just an employment status
                    is_employment_status = any(keyword in comment_lower for keyword in employment_keywords) and len(comment.split()) <= 3
                    if not is_employment_status:
                        filtered_comments.append(comment)
                
                for comment in filtered_comments:
                    story.append(Paragraph(f"{sanitize_comment(comment)}", self.styles['CustomBody']))
            elif q16_data['type'] == 'categorical' and 'most_common' in q16_data:
                for response, count in q16_data['most_common']:
                    if response and response.strip() and response.lower() not in ['na', 'n/a', 'none', '']:
                        response_lower = str(response).lower()
                        # Filter out employment status responses
                        is_employment_status = any(keyword in response_lower for keyword in employment_keywords) and len(str(response).split()) <= 3
                        if not is_employment_status:
                            story.append(Paragraph(f"{sanitize_comment(response)}", self.styles['CustomBody']))
            
            story.append(Spacer(1, 12))
        
        if not suppress_disaggregates and 'Q17' in analysis['responses']:
            story.append(Paragraph("Q17. Would you be open to providing a testimonial about your experience that we could share with future students?", self.styles['CustomSubHeading']))
            story.append(Paragraph("If yes, you will be directed to another survey where you can share your experience and comments. The survey you have just completed is separate and will remain anonymous.", self.styles['SmallText']))
            
            q17_data = analysis['responses']['Q17']
            if q17_data.get('privacy_suppressed'):
                story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))
            
            if q17_data['type'] == 'categorical' and 'distribution' in q17_data:
                dist = q17_data['distribution']
                yes_count = dist.get('Yes', 0)
                no_count = dist.get('No', 0)
                if yes_count > 0:
                    story.append(Paragraph(f"Yes: {yes_count} response(s)", self.styles['BulletPoint']))
                if no_count > 0:
                    story.append(Paragraph(f"No: {no_count} response(s)", self.styles['BulletPoint']))
            
            story.append(Spacer(1, 12))
        
        story.append(Spacer(1, 20))
        
        # Course Components Analysis
        story.append(Paragraph("Course Components Analysis", self.styles['CustomHeading']))
        story.append(Paragraph("Please rate the usefulness of each of the following course components:", self.styles['CustomSubHeading']))
        
        # Create a table for course components
        component_labels = getattr(self, 'component_labels', None) or {
            'Q4_1': 'Interactive live sessions',
            'Q4_2': 'Podcast recordings',
            'Q4_3': 'Videos',
            'Q4_4': 'Readings',
            'Q4_5': 'Discussion posts',
            'Q4_6': 'Other, please specify'
        }
        component_questions = list(component_labels)
        
        # Define rating options in order from most to least useful
        # Map normalized keys to display values
        rating_map = {
            'very useful': 'Very useful',
            'somewhat useful': 'Somewhat useful',
            'neutral': 'Neutral',
            'not very useful': 'Not very useful',
            'not at all useful': 'Not at all useful',
            'not useful at all': 'Not at all useful',
            'not applicable': 'Not applicable'
        }
        rating_options = ['Very useful', 'Somewhat useful', 'Neutral', 'Not very useful', 'Not at all useful']
        
        # Build table data
        table_data = []
        # Header row
        header = ['Component'] + rating_options + ['Total']
        table_data.append(self._header_cells(header))
        
        # Data rows
        for q_code in component_questions:
            label = component_labels.get(q_code, q_code)
            row = [label]
            
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical' and 'distribution' in data:
                    dist = data['distribution']
                    total = data['count']
                    
                    # Normalize distribution keys for case-insensitive matching
                    normalized_dist = {}
                    for key, value in dist.items():
                        if key:
                            normalized_key = str(key).lower().strip()
                            # Find matching display value
                            display_key = rating_map.get(normalized_key, key)
                            normalized_dist[display_key] = normalized_dist.get(display_key, 0) + value
                    
                    # Add count for each rating option
                    for rating in rating_options:
                        count = normalized_dist.get(rating, 0)
                        if count > 0:
                            percentage = (count / total * 100) if total > 0 else 0
                            row.append(f"{count} ({percentage:.0f}%)")
                        else:
                            row.append("0")
                    
                    # Add total
                    row.append(str(total))
                else:
                    # No data for this component
                    row.extend(["0"] * len(rating_options))
                    row.append("0")
            else:
                # Component not found
                row.extend(["0"] * len(rating_options))
                row.append("0")
            
            table_data.append(row)
        
        # Create and style the table
        if len(table_data) > 1:
            # Calculate column widths
            col_widths = [2.05*inch] + [0.72*inch] * len(rating_options) + [0.55*inch]
            table = Table(table_data, colWidths=col_widths)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),  # Left align component names
                ('ALIGN', (1, 0), (-1, -1), 'CENTER'),  # Center align data columns
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('FONTSIZE', (0, 1), (0, -1), 8),  # Component names
                ('FONTSIZE', (1, 1), (-1, -1), 7),  # Data cells
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('TOPPADDING', (0, 1), (-1, -1), 6),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
                ('LEFTPADDING', (0, 0), (-1, -1), 4),
                ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            story.append(table)
            story.append(Spacer(1, 12))
        
        # Check for Q4_6_TEXT (Other component text)
        if 'Q4_6_TEXT' in analysis.get('responses', {}):
            other_text = analysis['responses']['Q4_6_TEXT']
            if other_text.get('type') == 'text' and 'responses' in other_text:
                other_responses = [r for r in other_text['responses'] if r and str(r).strip()]
                if other_responses:
                    story.append(Paragraph("<b>Other components specified:</b>", self.styles['CustomSubHeading']))
                    for resp in other_responses:
                        story.append(Paragraph(f"• {resp}", self.styles['BulletPoint']))
                    story.append(Spacer(1, 12))
        
        # Q5 - Course Difficulty
        if 'Q5' in analysis['responses']:
            story.append(Paragraph("Q5. How would you rate the course in terms of level of difficulty?", self.styles['CustomSubHeading']))
            q5_data = analysis['responses']['Q5']
            if q5_data.get('privacy_suppressed'):
                story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))
            
            if q5_data['type'] == 'categorical' and 'distribution' in q5_data:
                dist = q5_data['distribution']
                for response, count in dist.items():
                    if response and str(response).strip() and str(response).lower() not in ['na', 'n/a', 'none', '']:
                        story.append(Paragraph(f"{response}: {count} response(s)", self.styles['BulletPoint']))
            
            # Check for Q5_10_TEXT (Other comment)
            if 'Q5_10_TEXT' in analysis.get('responses', {}):
                other_text = analysis['responses']['Q5_10_TEXT']
                if other_text.get('type') == 'text' and 'responses' in other_text:
                    other_responses = [r for r in other_text['responses'] if r and str(r).strip()]
                    for resp in other_responses:
                        story.append(Paragraph(f"<b>Other, please comment:</b> {resp}", self.styles['BulletPoint']))
            
            story.append(Spacer(1, 12))
        
        # Q6 - Weekly Workload
        if 'Q6' in analysis['responses']:
            story.append(Paragraph("Q6. Please rate the course in terms of weekly workload:", self.styles['CustomSubHeading']))
            q6_data = analysis['responses']['Q6']
            if q6_data.get('privacy_suppressed'):
                story.append(Paragraph(disclosure_suppression_notice(), self.styles['CustomBody']))
            
            if q6_data['type'] == 'categorical' and 'distribution' in q6_data:
                dist = q6_data['distribution']
                for response, count in dist.items():
                    if response and str(response).strip() and str(response).lower() not in ['na', 'n/a', 'none', '']:
                        story.append(Paragraph(f"{response}: {count} response(s)", self.styles['BulletPoint']))
            
            story.append(Spacer(1, 12))
        
        story.append(Spacer(1, 20))
        
        # Build PDF
        doc.build(story)
        _progress(f"📄 Generated PDF report: {filename}")
        return filepath
    
    def create_vertical_table_from_data(self, data, question_type):
        """Create a compact table, or a privacy notice for sparse data."""
        if data.get('privacy_suppressed'):
            return Paragraph(disclosure_suppression_notice(), self.styles['CustomBody'])

        if question_type == 'numeric':
            table_data = [
                ['Metric', 'Value'],
                ['Average', f"{data['mean']:.1f}"],
                ['Median', f"{data['median']:.1f}"],
                ['Min', f"{data['min']:.1f}"],
                ['Max', f"{data['max']:.1f}"],
                ['Total', str(data['count'])],
            ]
            widths = [2.5 * inch, 1.5 * inch]
        else:
            table_data = [['Response', 'Count', 'Percentage']]
            total = data.get('count', 0)
            for response, count in sorted(
                data.get('distribution', {}).items(), key=lambda item: str(item[0])
            ):
                percentage = (count / total) * 100 if total else 0
                table_data.append([str(response), str(count), f"{percentage:.1f}%"])
            if len(table_data) == 1:
                return Paragraph("No data available", self.styles['CustomBody'])
            widths = [4 * inch, 1 * inch, 1 * inch]

        table = Table(table_data, colWidths=widths)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        return table

    def _header_cells(self, labels):
        """Bold, centered, wrapping header cells so long scale labels stay inside their column."""
        style = ParagraphStyle('TableHeadWrap', parent=self.styles['Normal'], fontName='Helvetica-Bold',
                               fontSize=7.5, leading=9, alignment=1)
        first = ParagraphStyle('TableHeadWrapLeft', parent=style, alignment=0)
        return [Paragraph(xml_escape(str(label)), first if i == 0 else style)
                for i, label in enumerate(labels)]

    def create_likert_horizontal_table(self, analysis, category, title):
        """Create a horizontal Likert scale table"""
        if category == 'instructor':
            questions = ['Q1_1', 'Q1_2', 'Q1_3', 'Q1_4', 'Q1_5', 'Q1_6']
            scale_type = 'likert'
        elif category == 'course':
            questions = ['Q3_1', 'Q3_2', 'Q3_3', 'Q3_4', 'Q3_5', 'Q3_6', 'Q3_7']
            scale_type = 'likert'
        elif category == 'component':
            questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6']
            scale_type = 'usefulness'
        else:
            return Paragraph("No data available", self.styles['CustomBody'])
        
        # Create table data
        table_data = []
        
        if scale_type == 'likert':
            # Header row for Likert scale
            header = ['Question', 'Strongly Disagree', 'Disagree', 'Neutral', 'Agree', 'Strongly Agree', 'Mean']
            table_data.append(self._header_cells(header))
            
            # Data rows for Likert scale
            for q_code in questions:
                if q_code in analysis['responses']:
                    data = analysis['responses'][q_code]
                    if data['type'] == 'categorical':
                        # Get the full question text (no truncation)
                        question_text = data['question']
                        # Use Paragraph to allow text wrapping (8pt font for table)
                        question_para = Paragraph(xml_escape(str(question_text)), self.styles['TableQuestion'])
                        
                        row = [question_para]
                        
                        # Get response counts
                        distribution = data['distribution']
                        total = data['count']
                        
                        # Standard Likert scale responses
                        responses = ['Strongly Disagree', 'Disagree', 'Neutral', 'Agree', 'Strongly Agree']
                        for response in responses:
                            count = distribution.get(response, 0)
                            percentage = (count / total * 100) if total > 0 else 0
                            row.append(f"{count} ({percentage:.1f}%)")
                        
                        # Calculate mean score (1-5 scale)
                        score_map = {'Strongly Disagree': 1, 'Disagree': 2, 'Neutral': 3, 'Agree': 4, 'Strongly Agree': 5}
                        weighted_sum = sum(score_map.get(resp, 3) * distribution.get(resp, 0) for resp in responses)
                        mean_score = weighted_sum / total if total > 0 else 0
                        row.append(f"{mean_score:.2f}")
                        
                        table_data.append(row)
        
        elif scale_type == 'usefulness':
            # Header row for usefulness scale
            header = ['Question', 'Not Useful', 'Somewhat Useful', 'Neutral', 'Very Useful', 'Extremely Useful', 'Mean']
            table_data.append(self._header_cells(header))
            
            # Data rows for usefulness scale
            for q_code in questions:
                if q_code in analysis['responses']:
                    data = analysis['responses'][q_code]
                    if data['type'] == 'categorical':
                        # Get the full question text (no truncation)
                        question_text = data['question']
                        # Use Paragraph to allow text wrapping (8pt font for table)
                        question_para = Paragraph(xml_escape(str(question_text)), self.styles['TableQuestion'])
                        
                        row = [question_para]
                        
                        # Get response counts
                        distribution = data['distribution']
                        total = data['count']
                        
                        # Usefulness scale responses
                        responses = ['Not very useful', 'Somewhat useful', 'Neutral', 'Very useful', 'Extremely useful']
                        for response in responses:
                            count = distribution.get(response, 0)
                            percentage = (count / total * 100) if total > 0 else 0
                            row.append(f"{count} ({percentage:.1f}%)")
                        
                        # Calculate mean score (1-5 scale)
                        score_map = {'Not very useful': 1, 'Somewhat useful': 2, 'Neutral': 3, 'Very useful': 4, 'Extremely useful': 5}
                        weighted_sum = sum(score_map.get(resp, 3) * distribution.get(resp, 0) for resp in responses)
                        mean_score = weighted_sum / total if total > 0 else 0
                        row.append(f"{mean_score:.2f}")
                        
                        table_data.append(row)
        
        # Create table
        if len(table_data) > 1:  # More than just header
            # Increase width for question column to allow full text display
            # A4 with 1-inch margins leaves ~6.27in; keep the table inside it.
            table = Table(table_data, colWidths=[2.35*inch] + [0.66*inch] * 5 + [0.55*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (0, -1), 'LEFT'),  # Left align question column
                ('ALIGN', (1, 0), (-1, -1), 'CENTER'),  # Center align data columns
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('TOPPADDING', (0, 1), (-1, -1), 6),  # Add top padding for wrapped text
                ('BOTTOMPADDING', (0, 1), (-1, -1), 6),  # Add bottom padding for wrapped text
                ('LEFTPADDING', (0, 0), (-1, -1), 4),  # Add left padding
                ('RIGHTPADDING', (0, 0), (-1, -1), 4),  # Add right padding
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('FONTSIZE', (0, 1), (0, -1), 6),  # Slightly larger font for questions
                ('FONTSIZE', (1, 1), (-1, -1), 7),  # Smaller font for data
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),  # Align to top to allow text wrapping
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            return table
        else:
            return Paragraph("No data available for this category", self.styles['CustomBody'])
    
    def generate_all_section_reports(self):
        """Generate PDF reports for all course sections"""
        _progress("🚀 Starting comprehensive course section analysis...")
        
        # Load and clean data
        self.load_and_clean_data()
        
        # Identify course sections
        self.identify_course_sections()
        
        if not self.course_sections:
            _progress("❌ No course sections found!")
            return []
        
        # Create organized directory structure
        self.create_organized_directory_structure()
        
        # Generate PDF reports for each course section
        generated_files = []
        total_sections = sum(len(course['sections']) for course in self.course_sections.values())
        current_section = 0
        
        for course_key, course_info in self.course_sections.items():
            _progress(f"\n📚 Processing Course: {course_info['course_number']} - {course_info['course_title']}")
            
            for section_num, section_info in course_info['sections'].items():
                current_section += 1
                _progress(f"\n📊 Analyzing Section {section_num} ({current_section}/{total_sections})...")
                
                analysis = self.analyze_section_data(
                    course_info['course_number'], 
                    course_info['course_title'], 
                    section_num,
                    course_info.get('course_key'),
                    section_info.get('section_key')
                )
                
                if analysis:
                    filepath = self.generate_section_pdf(analysis)
                    generated_files.append(filepath)
                else:
                    _progress(f"⚠️ No data found for Section {section_num}")
        
        _progress(f"\n✅ Successfully generated {len(generated_files)} section PDF reports!")
        _progress(f"📁 Reports organized in: {self.base_output_dir}/")
        
        # Print directory structure
        self.print_directory_structure()
        
        return generated_files
    
    def print_directory_structure(self):
        """Print the organized directory structure"""
        _progress(f"\n📁 Generated Directory Structure:")
        _progress(f"{self.base_output_dir}/")
        
        for course_key, course_info in self.course_sections.items():
            course_dir = f"{course_info['course_number']}_{self.sanitize_filename(course_info['course_title'])}"
            _progress(f"├── {course_dir}/")
            
            for section_num in course_info['sections'].keys():
                _progress(f"│   ├── Section {section_num} report")
            _progress(f"│   └── ({len(course_info['sections'])} sections)")
