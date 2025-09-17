#!/usr/bin/env python3
"""
Course Analysis by Course Number
Analyzes survey data separated by CourseNumber with CourseSectionNumber and Instructor in overview
Generates PDF reports with filename format: CourseNumber - Course Title - StartDate
"""

import pandas as pd
import numpy as np
from collections import Counter
import os
from datetime import datetime
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY

class CourseAnalysisByNumber:
    def __init__(self, csv_files):
        """Initialize the system with CSV file paths"""
        self.csv_files = csv_files if isinstance(csv_files, list) else [csv_files]
        self.df = None
        self.courses = []  # Will contain course numbers
        self.questions = self.get_question_mapping()
        self.output_dir = "analysis_pdf_reports"
        
        # PDF styles
        self.styles = getSampleStyleSheet()
        self.setup_custom_styles()
        
    def setup_custom_styles(self):
        """Setup custom styles for PDF generation"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=16,
            spaceAfter=20,
            alignment=TA_CENTER,
            textColor=colors.black
        ))
        
        # Heading style
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading1'],
            fontSize=12,
            spaceAfter=10,
            spaceBefore=15,
            textColor=colors.black,
            borderWidth=0
        ))
        
        # Subheading style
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
        
        # Indented bullet point style for sub-items
        self.styles.add(ParagraphStyle(
            name='IndentedBulletPoint',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceAfter=3,
            leftIndent=40,
            bulletIndent=30,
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
            'Q3_5': 'The assignments facilitated learning',
            'Q3_6': 'Overall, I was satisfied with my course experience',
            'Q3_7': 'I would recommend this course to others',
            'Q4_1': 'Usefulness: Lecture videos with slides',
            'Q4_2': 'Usefulness: Self-paced slides with transcript',
            'Q4_3': 'Usefulness: Lecture video transcripts',
            'Q4_4': 'Usefulness: Interactive coding and multiple choice',
            'Q4_5': 'Usefulness: Assignments',
            'Q4_6': 'Usefulness: Other components',
            'Q5': 'How would you rate the course in terms of level of difficulty?',
            'Q6': 'Hours per week spent on course',
            'Q7': 'Which parts of the course were most helpful to you?',
            'Q8': 'Which parts of the course did you find less helpful / could be improved?',
            'Q9': 'How did you hear about this course?',
            'Q10': 'If you would like to be contacted by Extended Learning about your experience',
            'Q16': 'Additional feedback/comments about the course',
            'Q11': 'Course strengths',
            'Q12': 'Suggestions for course improvement',
            'Q13': 'Suggestions for instructor improvement',
            'Q14': 'Application of learned skills',
            'Q15': 'Current employment status',
            'Q16': 'Job title and industry',
            'Q17': 'Years of work experience',
            'CourseTitle': 'Course Title',
            'CourseSectionNumber': 'Course Section Number',
            'CourseNumber': 'Course Number',
            'SectionNumber': 'Section Number',
            'Instructor': 'Instructor',
            'StartDate': 'Start Date',
            'SectionStart': 'Section Start Date'
        }
    
    def load_and_clean_data(self):
        """Load and combine CSV files, then clean the data"""
        print("🔄 Loading and cleaning data...")
        
        # Load all CSV files
        dataframes = []
        for csv_file in self.csv_files:
            print(f"📂 Loading {csv_file}...")
            df = pd.read_csv(csv_file)
            dataframes.append(df)
        
        # Combine all dataframes
        self.df = pd.concat(dataframes, ignore_index=True)
        
        # Remove duplicates based on ResponseId if it exists
        if 'ResponseId' in self.df.columns:
            print(f"🔍 Removing duplicates based on ResponseId...")
            initial_count = len(self.df)
            self.df = self.df.drop_duplicates(subset=['ResponseId'], keep='first')
            final_count = len(self.df)
            if initial_count != final_count:
                print(f"✅ Removed {initial_count - final_count} duplicate responses")
        
        # Auto-detect and clean CSV format
        self.detect_and_clean_csv_format()
        
        # Handle different CSV structures
        self.standardize_columns()
        
        print(f"✅ Loaded {len(self.df)} total survey responses from {len(self.csv_files)} files")
        return self.df
    
    def detect_and_clean_csv_format(self):
        """Auto-detect CSV format and clean metadata rows"""
        print("🔍 Auto-detecting CSV format...")
        
        # Clean column names first
        self.df.columns = [col.split('"')[0] if '"' in col else col for col in self.df.columns]
        
        # Find the first row that looks like actual data
        data_start_row = self.find_data_start_row()
        
        if data_start_row > 0:
            print(f"📋 Detected metadata rows: {data_start_row}, removing...")
            self.df = self.df.iloc[data_start_row:].reset_index(drop=True)
        else:
            print("📋 No metadata rows detected, using all data")
        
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
        print("🔧 Standardizing column names...")
        
        # Find and map essential columns
        self.map_essential_columns()
        
        # Map survey question columns
        self.map_survey_questions()
        
        # Validate required columns
        self.validate_required_columns()
    
    def map_essential_columns(self):
        """Map essential columns (Course Title, Instructor, Course Code, etc.)"""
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
                'Course Instructor', 'course_instructor', 'course instructor'
            ],
            'CourseNumber': [
                'CourseNumber', 'course_number', 'course number',
                'Course Number', 'course_number', 'Code', 'code'
            ],
            'CourseSectionNumber': [
                'CourseSectionNumber', 'course_section_number', 'course section number',
                'Course Section Number', 'course_section_number', 'Section Code', 'section code'
            ],
            'SectionNumber': [
                'SectionNumber', 'section_number', 'section number',
                'Section Number', 'section_number', 'Section', 'section'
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
                        print(f"✅ Mapped '{possible_name}' → '{standard_name}'")
                        break
    
    def map_survey_questions(self):
        """Map survey question columns to standard format"""
        print("📝 Mapping survey questions...")
        
        # Get all columns that look like questions
        question_columns = [col for col in self.df.columns if self.is_question_column(col)]
        
        # Map questions based on content analysis
        for col in question_columns:
            mapped_name = self.analyze_and_map_question(col)
            if mapped_name and mapped_name not in self.df.columns:
                self.df[mapped_name] = self.df[col]
                print(f"✅ Mapped question '{col}' → '{mapped_name}'")
    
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
                return 'Q1_1'
            elif any('communicat' in col_lower or 'effect' in col_lower for _ in [1]):
                return 'Q1_2'
            elif any('interest' in col_lower or 'inspire' in col_lower for _ in [1]):
                return 'Q1_3'
            elif any('feedback' in col_lower or 'progress' in col_lower for _ in [1]):
                return 'Q1_4'
            elif any('support' in col_lower or 'concern' in col_lower for _ in [1]):
                return 'Q1_5'
            elif any('overall' in col_lower or 'effective' in col_lower for _ in [1]):
                return 'Q1_6'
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
            elif any('assign' in col_lower or 'facilitat' in col_lower for _ in [1]):
                return 'Q3_5'
            elif any('satisf' in col_lower or 'experience' in col_lower for _ in [1]):
                return 'Q3_6'
            elif any('recommend' in col_lower for _ in [1]):
                return 'Q3_7'
            elif any('comment' in col_lower or 'feedback' in col_lower for _ in [1]):
                return 'Q5'
        
        elif any('useful' in col_lower or 'helpful' in col_lower for _ in [1]):
            if any('video' in col_lower or 'lecture' in col_lower for _ in [1]):
                return 'Q4_1'
            elif any('slide' in col_lower or 'transcript' in col_lower for _ in [1]):
                return 'Q4_2'
            elif any('interactive' in col_lower or 'coding' in col_lower for _ in [1]):
                return 'Q4_4'
            elif any('assign' in col_lower for _ in [1]):
                return 'Q4_5'
        
        elif any('hour' in col_lower or 'time' in col_lower for _ in [1]):
            return 'Q6'
        
        elif any('office' in col_lower or 'attend' in col_lower for _ in [1]):
            return 'Q7'
        
        elif any('less helpful' in col_lower or 'improved' in col_lower or 'improve' in col_lower for _ in [1]):
            return 'Q8'
        
        # Direct mapping for Q8 if it's exactly Q8
        elif col_name == 'Q8':
            return 'Q8'
        
        elif any('difficult' in col_lower or 'level' in col_lower for _ in [1]):
            return 'Q10'
        
        elif any('employment' in col_lower or 'work' in col_lower for _ in [1]):
            return 'Q15'
        
        # If we can't map it, return None
        return None
    
    def validate_required_columns(self):
        """Validate that required columns exist"""
        required_columns = ['CourseNumber', 'CourseTitle']
        missing_columns = [col for col in required_columns if col not in self.df.columns]
        
        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")
        
        print("✅ All required columns found")
    
    def identify_courses(self):
        """Identify unique courses by CourseNumber"""
        courses = self.df['CourseNumber'].dropna().unique()
        courses = [c for c in courses if str(c).strip() != '']
        self.courses = courses
        
        print(f"\n📋 Found {len(courses)} unique courses:")
        for i, course in enumerate(courses, 1):
            count = len(self.df[self.df['CourseNumber'] == course])
            course_title = self.df[self.df['CourseNumber'] == course]['CourseTitle'].iloc[0] if len(self.df[self.df['CourseNumber'] == course]) > 0 else 'Unknown'
            print(f"   {i}. {course} - {course_title} ({count} responses)")
        
        return courses
    
    def create_output_directory(self):
        """Create output directory for reports"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            print(f"📁 Created output directory: {self.output_dir}")
    
    def analyze_course_data(self, course_number):
        """Analyze data for a specific course number"""
        course_data = self.df[self.df['CourseNumber'] == course_number].copy()
        
        if len(course_data) == 0:
            return None
        
        analysis = {
            'course_number': course_number,
            'total_responses': len(course_data),
            'responses': {}
        }
        
        # Get course metadata
        analysis['course_title'] = course_data['CourseTitle'].iloc[0] if 'CourseTitle' in course_data.columns else 'Unknown'
        analysis['course_section_numbers'] = course_data['CourseSectionNumber'].dropna().unique().tolist() if 'CourseSectionNumber' in course_data.columns else []
        analysis['section_numbers'] = course_data['SectionNumber'].dropna().unique().tolist() if 'SectionNumber' in course_data.columns else []
        analysis['instructors'] = course_data['Instructor'].dropna().unique().tolist() if 'Instructor' in course_data.columns else []
        
        # Add date information
        analysis['start_dates'] = course_data['StartDate'].dropna().unique().tolist() if 'StartDate' in course_data.columns else []
        analysis['end_dates'] = course_data['EndDate'].dropna().unique().tolist() if 'EndDate' in course_data.columns else []
        analysis['recorded_dates'] = course_data['RecordedDate'].dropna().unique().tolist() if 'RecordedDate' in course_data.columns else []
        
        # Analyze each question
        for q_code, q_desc in self.questions.items():
            if q_code in course_data.columns:
                responses = course_data[q_code].dropna()
                
                if len(responses) > 0:
                    if q_code in ['Q6', 'Q7']:  # Numeric questions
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
                        if q_code in ['Q2', 'Q5', 'Q11', 'Q12', 'Q13', 'Q14', 'Q16']:  # Text questions
                            analysis['responses'][q_code] = {
                                'question': q_desc,
                                'type': 'text',
                                'count': len(responses),
                                'responses': responses.tolist()
                            }
                        else:  # Categorical questions
                            response_counts = Counter(responses)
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
    
    def create_descriptive_filename(self, analysis):
        """Create a descriptive filename: CourseNumber - Course Title - StartDate"""
        # Start with course number
        course_number = str(analysis['course_number']).replace(' ', '_').replace(',', '').replace(':', '').replace('/', '_')
        
        # Add course title (shortened)
        course_title = analysis['course_title']
        if len(course_title) > 30:
            course_title = course_title[:30] + "..."
        course_title = course_title.replace(' ', '_').replace(',', '').replace(':', '').replace('/', '_')
        
        # Add start date
        start_date = ""
        if analysis.get('start_dates'):
            try:
                start_date_obj = analysis['start_dates'][0]
                if isinstance(start_date_obj, str):
                    # Extract date part if it's a datetime string
                    if ' ' in start_date_obj:
                        start_date_obj = start_date_obj.split(' ')[0]
                    start_date = start_date_obj.replace('-', '').replace('/', '')
                else:
                    start_date = str(start_date_obj).replace('-', '').replace('/', '')
            except:
                start_date = "UnknownDate"
        else:
            start_date = "UnknownDate"
        
        # Combine all parts
        filename = f"{course_number} - {course_title} - {start_date}.pdf"
        
        # Ensure filename is not too long (max 200 characters)
        if len(filename) > 200:
            # Truncate but keep the essential parts
            filename = f"{course_number} - {course_title[:20]} - {start_date}.pdf"
        
        return filename
    
    def create_likert_horizontal_table(self, analysis, question_group, group_name):
        """Create horizontal table with Likert scales as columns and statements as rows"""
        questions = []
        if question_group == 'instructor':
            questions = ['Q1_1', 'Q1_2', 'Q1_3', 'Q1_4', 'Q1_5', 'Q1_6']
        elif question_group == 'course':
            questions = ['Q3_1', 'Q3_2', 'Q3_3', 'Q3_4', 'Q3_5', 'Q3_6', 'Q3_7']
        elif question_group == 'component':
            questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6']
        
        # Likert scale options - different scales for different question groups
        if question_group == 'component':
            likert_options = ['Not useful at all', 'Not very useful', 'Neutral', 'Somewhat useful', 'Very useful']
        else:
            likert_options = ['Strongly Disagree', 'Disagree', 'Neutral', 'Agree', 'Strongly Agree']
        
        # Create table header
        table_data = [['Statement'] + likert_options + ['Total']]
        
        # Add each question as a row
        for q_code in questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    # Get the question text (keep full text, don't truncate)
                    question_text = data['question']
                    
                    # Create row data
                    row = [question_text]
                    total_responses = data['count']
                    
                    # Add counts for each Likert option
                    for option in likert_options:
                        count = data['distribution'].get(option, 0)
                        percentage = (count / total_responses) * 100 if total_responses > 0 else 0
                        row.append(f"{count} ({percentage:.1f}%)")
                    
                    # Add total
                    row.append(str(total_responses))
                    table_data.append(row)
        
        # Create table with appropriate column widths - make statement column wider
        col_widths = [3.5*inch] + [0.8*inch] * len(likert_options) + [0.6*inch]
        table = Table(table_data, colWidths=col_widths)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),  # Statement column left-aligned
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),  # Data columns center-aligned
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 1), (-1, -1), 8),  # Add top padding for data rows
            ('BOTTOMPADDING', (0, 1), (-1, -1), 8),  # Add bottom padding for data rows
            ('LEFTPADDING', (0, 1), (-1, -1), 6),  # Add left padding
            ('RIGHTPADDING', (0, 1), (-1, -1), 6),  # Add right padding
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),  # Align to top to allow text wrapping
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        
        return table

    def create_vertical_table_from_data(self, data, question_type):
        """Create a vertical table layout from response data"""
        if question_type == 'categorical':
            # Define all possible response options for different question types
            all_options = self.get_all_response_options(data['question'])
            
            # Create vertical table data
            table_data = [['Response', 'Count', 'Percentage']]  # Header row
            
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
    
    def get_all_response_options(self, question_text):
        """Get all possible response options for a question"""
        question_text_lower = question_text.lower()
        
        # Define all possible response options for different question types
        # Q9 - How did you hear about this course? (check this first)
        if 'how did you hear' in question_text.lower() or 'Q9' in question_text or 'hear about this course' in question_text.lower() or 'please check all that apply' in question_text.lower():
            return [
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
        elif 'Q1_' in question_text or 'instructor' in question_text.lower():
            return [
                'Strongly Agree',
                'Agree', 
                'Neutral',
                'Disagree',
                'Strongly Disagree'
            ]
        elif 'useful' in question_text.lower() or 'Q4_' in question_text:
            return [
                'Very useful',
                'Somewhat useful',
                'Neutral',
                'Not very useful',
                'Not useful at all'
            ]
        elif 'Q3_' in question_text or 'course' in question_text.lower():
            return [
                'Strongly Agree',
                'Agree', 
                'Neutral',
                'Disagree',
                'Strongly Disagree'
            ]
        elif 'difficulty' in question_text.lower() or 'Q10' in question_text:
            return [
                'Too easy',
                'The right level',
                'Too difficult',
                'Other, please comment:'
            ]
        elif 'employment' in question_text.lower() or 'Q15' in question_text:
            return [
                'Working full-time',
                'Working part-time',
                'Unemployed',
                'Self-employed',
                'Other, please specify'
            ]
        else:
            # For other questions, return common options
            return [
                'Yes',
                'No',
                'Neutral',
                'Other'
            ]
    
    def generate_executive_summary(self, analysis):
        """Generate intelligent executive summary with key findings"""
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
        
        # Key strengths from comment analysis
        key_strengths = self.extract_key_strengths(analysis)
        if key_strengths:
            summary_points.append("<b>Key Strengths:</b>")
            for strength in key_strengths[:3]:
                strength_desc = self.get_strength_description(strength)
                summary_points.append(f"{strength}: {strength_desc}")
        
        # Areas for improvement from comment analysis
        improvement_areas = self.extract_improvement_areas(analysis)
        if improvement_areas:
            summary_points.append("<b>Areas for Improvement:</b>")
            for improvement in improvement_areas[:3]:
                improvement_desc = self.get_improvement_description(improvement)
                summary_points.append(f"{improvement}: {improvement_desc}")
        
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
        
        # Analyze Q2 - Comments about instructor (look for improvement themes)
        if 'Q2' in analysis['responses']:
            q2_data = analysis['responses']['Q2']
            if q2_data['type'] == 'text' and 'responses' in q2_data:
                comment_themes = self.analyze_comment_themes(q2_data['responses'], 'improvement')
                improvements.extend([theme for theme, count in comment_themes])
        
        # Analyze Q8 - Comments about course (look for improvement themes)
        if 'Q8' in analysis['responses']:
            q8_data = analysis['responses']['Q8']
            if q8_data['type'] == 'text' and 'responses' in q8_data:
                comment_themes = self.analyze_comment_themes(q8_data['responses'], 'improvement')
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
    
    def get_detailed_strengths_descriptions(self, strengths):
        """Convert strength themes to detailed descriptions"""
        strength_descriptions = {
            'Excellent Instructor Performance': 'Instructor demonstrated exceptional teaching skills, knowledge, and student engagement',
            'Clear Communication': 'Instructor provided clear explanations, instructions, and feedback that students could easily understand',
            'Engaging Content': 'Course material was interesting, captivating, and held student attention throughout',
            'Practical Application': 'Course content included real-world examples, hands-on activities, and applicable skills',
            'Supportive Learning Environment': 'Instructor created a welcoming, encouraging atmosphere that supported student learning',
            'Well-Organized Course Structure': 'Course was logically structured with clear progression and well-planned content delivery',
            'Quality Course Materials': 'Resources, readings, and materials were comprehensive, relevant, and well-prepared',
            'Interactive Learning Experience': 'Course included meaningful discussions, collaboration, and student participation opportunities'
        }
        
        detailed_list = []
        for strength in strengths:
            if strength in strength_descriptions:
                detailed_list.append(f"{strength} ({strength_descriptions[strength]})")
            else:
                detailed_list.append(strength)
        
        return ', '.join(detailed_list)
    
    def get_detailed_improvements_descriptions(self, improvements):
        """Convert improvement themes to detailed descriptions"""
        improvement_descriptions = {
            'Communication Clarity Issues': 'Instructions, explanations, or feedback could be clearer and more understandable',
            'Course Pacing Concerns': 'Course speed was either too fast or too slow for optimal student learning',
            'Content Engagement Issues': 'Course material was not engaging enough or could be more interesting',
            'Technical Issues': 'Technology, platform, or technical problems hindered the learning experience',
            'Course Organization Issues': 'Course structure, flow, or organization could be improved for better clarity',
            'Course Material Quality Issues': 'Resources, readings, or materials were outdated, insufficient, or of poor quality',
            'Limited Student Interaction': 'Course lacked sufficient discussion, collaboration, or student participation opportunities',
            'Feedback and Support Issues': 'Students needed more timely, detailed, or helpful feedback and support',
            'Instructor Teaching Methods': 'Teaching approaches, methods, or delivery could be enhanced for better learning',
            'Course Content and Structure': 'Overall course design, content, or structure needs improvement'
        }
        
        detailed_list = []
        for improvement in improvements:
            if improvement in improvement_descriptions:
                detailed_list.append(f"{improvement} ({improvement_descriptions[improvement]})")
            else:
                detailed_list.append(improvement)
        
        return ', '.join(detailed_list)
    
    def get_strength_description(self, strength):
        """Get description for a single strength"""
        strength_descriptions = {
            'Excellent Instructor Performance': 'Instructor demonstrated exceptional teaching skills, knowledge, and student engagement',
            'Clear Communication': 'Instructor provided clear explanations, instructions, and feedback that students could easily understand',
            'Engaging Content': 'Course material was interesting, captivating, and held student attention throughout',
            'Practical Application': 'Course content included real-world examples, hands-on activities, and applicable skills',
            'Supportive Learning Environment': 'Instructor created a welcoming, encouraging atmosphere that supported student learning',
            'Well-Organized Course Structure': 'Course was logically structured with clear progression and well-planned content delivery',
            'Quality Course Materials': 'Resources, readings, and materials were comprehensive, relevant, and well-prepared',
            'Interactive Learning Experience': 'Course included meaningful discussions, collaboration, and student participation opportunities'
        }
        return strength_descriptions.get(strength, 'Positive feedback identified in student comments')
    
    def get_improvement_description(self, improvement):
        """Get description for a single improvement area"""
        improvement_descriptions = {
            'Communication Clarity Issues': 'Instructions, explanations, or feedback could be clearer and more understandable',
            'Course Pacing Concerns': 'Course speed was either too fast or too slow for optimal student learning',
            'Content Engagement Issues': 'Course material was not engaging enough or could be more interesting',
            'Technical Issues': 'Technology, platform, or technical problems hindered the learning experience',
            'Course Organization Issues': 'Course structure, flow, or organization could be improved for better clarity',
            'Course Material Quality Issues': 'Resources, readings, or materials were outdated, insufficient, or of poor quality',
            'Limited Student Interaction': 'Course lacked sufficient discussion, collaboration, or student participation opportunities',
            'Feedback and Support Issues': 'Students needed more timely, detailed, or helpful feedback and support',
            'Instructor Teaching Methods': 'Teaching approaches, methods, or delivery could be enhanced for better learning',
            'Course Content and Structure': 'Overall course design, content, or structure needs improvement'
        }
        return improvement_descriptions.get(improvement, 'Area identified for improvement based on student feedback')
    
    def generate_course_pdf(self, analysis):
        """Generate PDF report for a specific course"""
        filename = self.create_descriptive_filename(analysis)
        filepath = os.path.join(self.output_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        story = []
        
        # Title
        title_text = f"{analysis['course_number']} - {analysis['course_title']} - Course Analysis"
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
            # Use indented style for Key Strengths and Areas for Improvement items
            if (": " in point and 
                ("Excellent Instructor Performance" in point or 
                 "Clear Communication" in point or 
                 "Practical Application" in point or
                 "Communication Clarity Issues" in point or
                 "Technical Issues" in point or
                 "Course Organization Issues" in point or
                 "Content Engagement Issues" in point or
                 "Course Pacing Concerns" in point or
                 "Course Material Quality Issues" in point or
                 "Limited Student Interaction" in point or
                 "Feedback and Support Issues" in point or
                 "Instructor Teaching Methods" in point or
                 "Course Content and Structure" in point or
                 "Engaging Content" in point or
                 "Supportive Learning Environment" in point or
                 "Well-Organized Course Structure" in point or
                 "Quality Course Materials" in point or
                 "Interactive Learning Experience" in point)):
                story.append(Paragraph(point, self.styles['IndentedBulletPoint']))
            else:
                story.append(Paragraph(point, self.styles['BulletPoint']))
        story.append(Spacer(1, 20))
        
        # Overview
        story.append(Paragraph("Course Overview", self.styles['CustomHeading']))
        
        # Overview as bullet points
        story.append(Paragraph(f"<b>Course Number:</b> {analysis['course_number']}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Course Title:</b> {analysis['course_title']}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Total Responses:</b> {analysis['total_responses']}", self.styles['BulletPoint']))
        
        if analysis.get('course_section_numbers'):
            story.append(Paragraph(f"<b>Course Section Numbers:</b> {', '.join(analysis['course_section_numbers'])}", self.styles['BulletPoint']))
        
        if analysis.get('section_numbers'):
            story.append(Paragraph(f"<b>Section Numbers:</b> {', '.join(analysis['section_numbers'])}", self.styles['BulletPoint']))
        
        if analysis.get('instructors'):
            story.append(Paragraph(f"<b>Instructors:</b> {', '.join(analysis['instructors'])}", self.styles['BulletPoint']))
        
        if analysis.get('start_dates'):
            story.append(Paragraph(f"<b>Start Dates:</b> {', '.join(analysis['start_dates'])}", self.styles['BulletPoint']))
        
        story.append(Spacer(1, 20))
        
        # Instructor Performance Analysis - Horizontal Likert Table
        story.append(Paragraph("Instructor Performance Analysis", self.styles['CustomHeading']))
        instructor_table = self.create_likert_horizontal_table(analysis, 'instructor', 'Instructor Performance')
        story.append(instructor_table)
        story.append(Spacer(1, 20))
        
        # Comments About Instructor
        if 'Q2' in analysis['responses']:
            story.append(Paragraph("Comments About Instructor", self.styles['CustomHeading']))
            comments = analysis['responses']['Q2']['responses']
            for i, comment in enumerate(comments[:5], 1):
                if comment.strip():
                    story.append(Paragraph(f"\"{comment}\"", self.styles['BulletPoint']))
            story.append(Spacer(1, 20))
        
        # Course Evaluation Analysis - Horizontal Likert Table
        story.append(Paragraph("Course Evaluation Analysis", self.styles['CustomHeading']))
        course_table = self.create_likert_horizontal_table(analysis, 'course', 'Course Evaluation')
        story.append(course_table)
        story.append(Spacer(1, 20))
        
        # Comments About Course
        story.append(Paragraph("Comments About Course", self.styles['CustomHeading']))
        
        # Q8 - Which parts of the course did you find less helpful / could be improved?
        if 'Q8' in analysis['responses']:
            story.append(Paragraph("Which parts of the course did you find less helpful / could be improved?", self.styles['CustomSubHeading']))
            q8_data = analysis['responses']['Q8']
            
            # Handle both text and categorical types for Q8
            if q8_data['type'] == 'text' and 'responses' in q8_data:
                comments = q8_data['responses']
                for i, comment in enumerate(comments[:5], 1):
                    if comment.strip():
                        story.append(Paragraph(f"\"{comment}\"", self.styles['BulletPoint']))
            elif q8_data['type'] == 'categorical' and 'most_common' in q8_data:
                # For categorical data, show the most common responses
                for i, (response, count) in enumerate(q8_data['most_common'][:5], 1):
                    if response.strip() and response.lower() not in ['na', 'n/a', 'none', '']:
                        story.append(Paragraph(f"\"{response}\"", self.styles['BulletPoint']))
            
            story.append(Spacer(1, 12))
        
        # Q16 - Additional feedback/comments about the course
        if 'Q16' in analysis['responses']:
            story.append(Paragraph("Additional Feedback/Comments About Course", self.styles['CustomSubHeading']))
            q16_data = analysis['responses']['Q16']
            
            # Handle both text and categorical types for Q16
            if q16_data['type'] == 'text' and 'responses' in q16_data:
                comments = q16_data['responses']
                for i, comment in enumerate(comments[:5], 1):
                    if comment.strip():
                        story.append(Paragraph(f"\"{comment}\"", self.styles['BulletPoint']))
            elif q16_data['type'] == 'categorical' and 'most_common' in q16_data:
                # For categorical data, show the most common responses
                for i, (response, count) in enumerate(q16_data['most_common'][:5], 1):
                    if response.strip() and response.lower() not in ['na', 'n/a', 'none', '']:
                        story.append(Paragraph(f"\"{response}\"", self.styles['BulletPoint']))
            story.append(Spacer(1, 12))
        
        story.append(Spacer(1, 20))
        
        # Course Components Analysis - Horizontal Likert Table
        story.append(Paragraph("Course Components Analysis", self.styles['CustomHeading']))
        component_table = self.create_likert_horizontal_table(analysis, 'component', 'Course Components')
        story.append(component_table)
        story.append(Spacer(1, 20))
        
        # Student Demographics Analysis
        story.append(Paragraph("Student Demographics Analysis", self.styles['CustomHeading']))
        
        
        # Study time
        if 'Q6' in analysis['responses']:
            story.append(Paragraph("Study Time", self.styles['CustomSubHeading']))
            study_data = analysis['responses']['Q6']
            if 'mean' in study_data:
                study_table = self.create_vertical_table_from_data(study_data, 'numeric')
            else:
                study_table = self.create_vertical_table_from_data(study_data, 'categorical')
            story.append(study_table)
            story.append(Spacer(1, 12))
        
        # Q9 - How did you hear about this course?
        if 'Q9' in analysis['responses']:
            story.append(Paragraph("How did you hear about this course?", self.styles['CustomBody']))
            q9_data = analysis['responses']['Q9']
            if q9_data['type'] == 'categorical' and 'distribution' in q9_data:
                marketing_table = self.create_vertical_table_from_data(q9_data, 'categorical')
                story.append(marketing_table)
            story.append(Spacer(1, 8))
        
        # Build PDF
        doc.build(story)
        print(f"📄 Generated PDF report: {filename}")
        return filepath
    
    def generate_all_course_reports(self):
        """Generate PDF reports for all courses"""
        print("🚀 Starting automated course analysis by course number...")
        
        # Load and clean data
        self.load_and_clean_data()
        
        # Identify courses
        self.identify_courses()
        
        # Create output directory
        self.create_output_directory()
        
        # Generate PDF reports for each course
        generated_files = []
        for course in self.courses:
            print(f"\n📊 Analyzing Course {course}...")
            analysis = self.analyze_course_data(course)
            if analysis:
                filepath = self.generate_course_pdf(analysis)
                generated_files.append(filepath)
        
        print(f"\n✅ Successfully generated {len(generated_files)} course PDF reports!")
        print(f"📁 Reports saved in: {self.output_dir}/")
        
        return generated_files

def main():
    """Main function to run the course analysis system"""
    print("🎯 Course Analysis by Course Number System")
    print("=" * 60)
    
    # Initialize system with both CSV files
    csv_files = [
        "/Users/chhavinayyar/CPP/data/Cyber Surveys 2025 - D1 test_September 17, 2025_11.04.csv",
        "/Users/chhavinayyar/CPP/data/Cyber Surveys 2025 - D1 test_September 17, 2025_11.06.csv"
    ]
    
    system = CourseAnalysisByNumber(csv_files)
    
    # Generate all course reports
    generated_files = system.generate_all_course_reports()
    
    print(f"\n🎉 Course Analysis Complete!")
    print(f"📊 Generated {len(generated_files)} individual course PDF reports")
    print(f"📁 All PDF files saved in: {system.output_dir}/")

if __name__ == "__main__":
    main()
