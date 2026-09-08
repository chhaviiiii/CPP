#!/usr/bin/env python3
"""
Ethical Hacking Course Analysis by Section
Analyzes survey data for Ethical Hacking course (0165) separated by CourseSectionNumber
Generates separate PDF reports for each section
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
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_JUSTIFY

class EthicalHackingSectionAnalysis:
    def __init__(self, csv_files):
        """Initialize the system with CSV file paths"""
        self.csv_files = csv_files if isinstance(csv_files, list) else [csv_files]
        self.df = None
        self.sections = []  # Will contain section numbers for Ethical Hacking course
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
            'Q5': 'Additional comments/feedback about the course',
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
        """Load and clean data from CSV files"""
        print("🔄 Loading and cleaning data...")
        
        all_dataframes = []
        
        for csv_file in self.csv_files:
            print(f"📂 Loading {csv_file}...")
            df = pd.read_csv(csv_file)
            all_dataframes.append(df)
        
        # Combine all dataframes
        self.df = pd.concat(all_dataframes, ignore_index=True)
        
        # Remove duplicates based on ResponseId
        initial_count = len(self.df)
        self.df = self.df.drop_duplicates(subset=['ResponseId'], keep='first')
        removed_count = initial_count - len(self.df)
        if removed_count > 0:
            print(f"✅ Removed {removed_count} duplicate responses")
        
        # Auto-detect and remove metadata rows
        print("🔍 Auto-detecting CSV format...")
        metadata_rows = 0
        for idx, row in self.df.iterrows():
            if pd.isna(row.get('ResponseId')) or str(row.get('ResponseId')).startswith('Response ID'):
                metadata_rows += 1
            else:
                break
        
        if metadata_rows > 0:
            print(f"📋 Detected metadata rows: {metadata_rows}, removing...")
            self.df = self.df.iloc[metadata_rows:].reset_index(drop=True)
        
        # Standardize column names
        print("🔧 Standardizing column names...")
        column_mapping = {
            'Full Course Code': 'CourseCode',
            'Q1': 'Instructor'  # This contains instructor names
        }
        self.df = self.df.rename(columns=column_mapping)
        
        # Map survey questions
        self.map_survey_questions()
        
        print(f"✅ Loaded {len(self.df)} total survey responses from {len(self.csv_files)} files")
    
    def map_survey_questions(self):
        """Map survey questions to standard codes"""
        print("📝 Mapping survey questions...")
        
        for col in self.df.columns:
            if self.is_question_column(col):
                mapped_name = self.analyze_and_map_question(col)
                if mapped_name and mapped_name != col:
                    self.df = self.df.rename(columns={col: mapped_name})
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
            if any('lecture' in col_lower or 'presentation' in col_lower for _ in [1]):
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
    
    def identify_sections(self):
        """Identify unique sections for Ethical Hacking course (0165)"""
        print("🔍 Identifying Ethical Hacking course sections...")
        
        # Filter for Ethical Hacking course (0165)
        ethical_hacking_data = self.df[
            (self.df['CourseNumber'] == '0165') | 
            (self.df['CourseNumber'] == 165) |
            (self.df['CourseTitle'].str.contains('Ethical Hacking', case=False, na=False))
        ]
        
        if len(ethical_hacking_data) == 0:
            print("❌ No Ethical Hacking course data found!")
            return
        
        # Get unique sections
        sections = ethical_hacking_data['CourseSectionNumber'].dropna().unique()
        self.sections = sorted([str(section) for section in sections])
        
        print(f"📋 Found {len(self.sections)} unique Ethical Hacking course sections:")
        for i, section in enumerate(self.sections, 1):
            section_data = ethical_hacking_data[ethical_hacking_data['CourseSectionNumber'] == section]
            response_count = len(section_data)
            print(f"   {i}. Section {section} ({response_count} responses)")
    
    def analyze_section_data(self, section_number):
        """Analyze data for a specific section"""
        # Filter data for this section
        section_data = self.df[
            (self.df['CourseSectionNumber'] == section_number) &
            ((self.df['CourseNumber'] == '0165') | 
             (self.df['CourseNumber'] == 165) |
             (self.df['CourseTitle'].str.contains('Ethical Hacking', case=False, na=False)))
        ]
        
        if len(section_data) == 0:
            return None
        
        # Get basic info
        course_title = section_data['CourseTitle'].iloc[0] if 'CourseTitle' in section_data.columns else "Ethical Hacking Certification Training"
        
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
            'section_number': section_number,
            'course_title': course_title,
            'course_number': '0165',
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
        """Create a descriptive filename: Section - Course Title - StartDate"""
        # Start with section number
        section = str(analysis['section_number']).replace(' ', '_').replace(',', '').replace(':', '').replace('/', '_')
        
        # Add course title (shortened)
        course_title = "Ethical_Hacking_Certification_Training"
        
        # Add start date if available
        if analysis.get('start_dates'):
            start_date = analysis['start_dates'][0]
            if isinstance(start_date, str) and len(start_date) >= 10:
                date_str = start_date[:10].replace('-', '')
            else:
                date_str = datetime.now().strftime('%Y%m%d')
        else:
            date_str = datetime.now().strftime('%Y%m%d')
        
        filename = f"0165_Section_{section} - {course_title} - {date_str}.pdf"
        return filename
    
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
    
    def generate_section_pdf(self, analysis):
        """Generate PDF report for a specific section"""
        filename = self.create_descriptive_filename(analysis)
        filepath = os.path.join(self.output_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        story = []
        
        # Title
        title_text = f"Ethical Hacking Certification Training - Section {analysis['section_number']} - Course Analysis"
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
            story.append(Paragraph(f"<b>Instructors:</b> {', '.join(analysis['instructors'])}", self.styles['BulletPoint']))
        
        if analysis.get('start_dates'):
            story.append(Paragraph(f"<b>Start Dates:</b> {', '.join(analysis['start_dates'])}", self.styles['BulletPoint']))
        
        story.append(Spacer(1, 20))
        
        # Instructor Performance Analysis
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
        
        # Course Evaluation Analysis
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
        
        # Course Components Analysis
        story.append(Paragraph("Course Components Analysis", self.styles['CustomHeading']))
        component_table = self.create_likert_horizontal_table(analysis, 'component', 'Course Components')
        story.append(component_table)
        story.append(Spacer(1, 20))
        
        # Build PDF
        doc.build(story)
        print(f"📄 Generated PDF report: {filename}")
        return filepath
    
    def create_likert_horizontal_table(self, analysis, category, title):
        """Create a horizontal Likert scale table"""
        if category == 'instructor':
            questions = ['Q1_1', 'Q1_2', 'Q1_3', 'Q1_4', 'Q1_5', 'Q1_6']
        elif category == 'course':
            questions = ['Q3_1', 'Q3_2', 'Q3_3', 'Q3_4', 'Q3_5', 'Q3_6', 'Q3_7']
        elif category == 'component':
            questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6']
        else:
            return Paragraph("No data available", self.styles['CustomBody'])
        
        # Create table data
        table_data = []
        
        # Header row
        header = ['Question', 'Strongly Disagree', 'Disagree', 'Neutral', 'Agree', 'Strongly Agree', 'Mean']
        table_data.append(header)
        
        # Data rows
        for q_code in questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    # Get the question text (keep full text, don't truncate)
                    question_text = data['question']
                    
                    # Truncate question text if too long
                    if len(question_text) > 50:
                        question_text = question_text[:47] + "..."
                    
                    row = [question_text]
                    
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
        
        # Create table
        if len(table_data) > 1:  # More than just header
            table = Table(table_data, colWidths=[2.5*inch, 0.8*inch, 0.8*inch, 0.8*inch, 0.8*inch, 0.8*inch, 0.6*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('FONTSIZE', (0, 1), (-1, -1), 7),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),  # Align to top to allow text wrapping
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            return table
        else:
            return Paragraph("No data available for this category", self.styles['CustomBody'])
    
    def create_output_directory(self):
        """Create output directory if it doesn't exist"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            print(f"📁 Created output directory: {self.output_dir}")
    
    def generate_all_section_reports(self):
        """Generate PDF reports for all Ethical Hacking course sections"""
        print("🚀 Starting Ethical Hacking course section analysis...")
        
        # Load and clean data
        self.load_and_clean_data()
        
        # Identify sections
        self.identify_sections()
        
        if not self.sections:
            print("❌ No Ethical Hacking course sections found!")
            return []
        
        # Create output directory
        self.create_output_directory()
        
        # Generate PDF reports for each section
        generated_files = []
        for section in self.sections:
            print(f"\n📊 Analyzing Section {section}...")
            analysis = self.analyze_section_data(section)
            if analysis:
                filepath = self.generate_section_pdf(analysis)
                generated_files.append(filepath)
        
        print(f"\n✅ Successfully generated {len(generated_files)} section PDF reports!")
        print(f"📁 Reports saved in: {self.output_dir}/")
        
        return generated_files

def main():
    """Main function to run the Ethical Hacking section analysis"""
    print("🎯 Ethical Hacking Course Section Analysis System")
    print("=" * 60)
    
    # Get CSV files from data directory
    data_dir = "data"
    csv_files = []
    
    if os.path.exists(data_dir):
        for file in os.listdir(data_dir):
            if file.endswith('.csv'):
                csv_files.append(os.path.join(data_dir, file))
    
    if not csv_files:
        print("❌ No CSV files found in the data directory!")
        return
    
    # Initialize and run analysis
    analyzer = EthicalHackingSectionAnalysis(csv_files)
    generated_files = analyzer.generate_all_section_reports()
    
    if generated_files:
        print(f"\n🎉 Ethical Hacking Section Analysis Complete!")
        print(f"📊 Generated {len(generated_files)} individual section PDF reports")
        print(f"📁 All PDF files saved in: {analyzer.output_dir}/")
    else:
        print("\n❌ No reports were generated. Please check your data.")

if __name__ == "__main__":
    main()
