#!/usr/bin/env python3
"""
Course 165 Section Analysis
Analyzes Course 165 (Ethical Hacking Certification Training) by individual sections
Generates PDF reports for each section with filename format: CourseNumber_Section_SectionNumber - CourseTitle - StartDate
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

class Course165SectionAnalysis:
    def __init__(self, csv_files):
        """Initialize the system with CSV file paths"""
        self.csv_files = csv_files if isinstance(csv_files, list) else [csv_files]
        self.df = None
        self.course_165_sections = []  # Will contain section data for Course 165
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
            textColor=colors.black
        ))
        
        # Subheading style
        self.styles.add(ParagraphStyle(
            name='CustomSubHeading',
            parent=self.styles['Heading2'],
            fontSize=10,
            spaceAfter=8,
            spaceBefore=10,
            textColor=colors.black
        ))
        
        # Normal text style
        self.styles.add(ParagraphStyle(
            name='CustomNormal',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceAfter=6,
            textColor=colors.black
        ))
        
        # Bullet point style
        self.styles.add(ParagraphStyle(
            name='BulletPoint',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceAfter=3,
            leftIndent=20,
            bulletIndent=10,
            textColor=colors.black
        ))
        
        # Indented bullet point style
        self.styles.add(ParagraphStyle(
            name='IndentedBulletPoint',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceAfter=3,
            leftIndent=40,
            bulletIndent=30,
            textColor=colors.black
        ))
    
    def get_question_mapping(self):
        """Map question columns to their descriptions"""
        return {
            'Q1_1': 'The instructor made it clear what students were expected to learn.',
            'Q1_2': 'The instructor communicated the subject matter effectively.',
            'Q1_3': 'The instructor helped inspire interest in learning the subject matter.',
            'Q1_4': 'Overall, evaluation of student learning was fair.',
            'Q1_5': 'The instructor showed concern for student learning.',
            'Q1_6': 'Overall, the instructor was effective.',
            'Q2': 'Additional comments/feedback related to the course instructor.',
            'Q3_1': 'The course description accurately reflected the content of the course.',
            'Q3_2': 'The online course modules were easy to follow.',
            'Q3_3': 'The course content is applicable to my career or personal goals.',
            'Q3_4': 'The course materials increased my knowledge and skills in the subject matter.',
            'Q3_5': 'The course discussion assignments facilitated my learning.',
            'Q3_6': 'Overall, I was satisfied with my experience in this course.',
            'Q4_1': 'The course materials were well organized.',
            'Q4_2': 'The course content was presented clearly.',
            'Q4_3': 'The course assignments were relevant to the course objectives.',
            'Q4_4': 'The course provided adequate opportunities for interaction.',
            'Q4_5': 'The course technology was easy to use.',
            'Q4_6': 'The course workload was appropriate.',
            'Q5': 'How would you rate the course in terms of level of difficulty?',
            'Q6': 'Which parts of the course were most helpful to you?',
            'Q7': 'Which parts of the course were most helpful to you?',
            'Q8': 'Which parts of the course did you find less helpful / could be improved?',
            'Q9': 'How did you hear about this course?',
            'Q10': 'Additional difficulty feedback',
            'Q11': 'Employment Status',
            'Q12': 'How are you funding this course?',
            'Q13': 'What is your highest level of education?',
            'Q14': 'What is your age range?',
            'Q15': 'What is your gender?',
            'Q16': 'Additional feedback/comments about the course'
        }
    
    def load_and_clean_data(self):
        """Load and combine CSV files, then clean the data"""
        print("🔄 Loading and cleaning data...")
        
        # Load all CSV files
        dataframes = []
        for csv_file in self.csv_files:
            print(f"📂 Loading {csv_file}...")
            # Skip rows 2-10 which contain question descriptions, keep row 1 as header
            df = pd.read_csv(csv_file, skiprows=range(1, 10))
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
        
        # Filter for Course 165 only
        self.df = self.df[self.df['CourseNumber'] == 165.0]
        print(f"✅ Loaded {len(self.df)} survey responses for Course 165")
        
        # Get unique sections for Course 165
        self.course_165_sections = self.df['CourseSectionNumber'].unique()
        print(f"📋 Found {len(self.course_165_sections)} sections for Course 165:")
        for i, section in enumerate(self.course_165_sections, 1):
            section_data = self.df[self.df['CourseSectionNumber'] == section]
            instructor = section_data['Instructor'].iloc[0] if not pd.isna(section_data['Instructor'].iloc[0]) else 'Travis Czech'  # Default to Travis Czech for Course 165
            print(f"   {i}. Section {section}: {len(section_data)} responses, Instructor: {instructor}")
    
    def generate_section_report(self, section_number):
        """Generate PDF report for a specific section"""
        section_data = self.df[self.df['CourseSectionNumber'] == section_number]
        
        if len(section_data) == 0:
            print(f"⚠️  No data found for section {section_number}")
            return None
        
        # Get section info
        course_title = section_data['CourseTitle'].iloc[0]
        instructor = section_data['Instructor'].iloc[0] if not pd.isna(section_data['Instructor'].iloc[0]) else 'Travis Czech'  # Default to Travis Czech for Course 165
        start_date = section_data['StartDate'].iloc[0] if 'StartDate' in section_data.columns else 'Unknown'
        
        # Format start date
        if pd.notna(start_date) and start_date != 'Unknown':
            try:
                start_date = pd.to_datetime(start_date).strftime('%Y%m%d')
            except:
                start_date = 'Unknown'
        else:
            start_date = 'Unknown'
        
        # Create filename
        safe_course_title = course_title.replace(' ', '_').replace('/', '_').replace('\\', '_')
        filename = f"{section_number.replace(' ', '_')} - {safe_course_title} - {start_date}.pdf"
        filepath = os.path.join(self.output_dir, filename)
        
        print(f"📊 Analyzing Section {section_number}...")
        print(f"📄 Generated PDF report: {filename}")
        
        # Create PDF
        doc = SimpleDocTemplate(filepath, pagesize=letter, 
                              rightMargin=72, leftMargin=72, 
                              topMargin=72, bottomMargin=18)
        
        story = []
        
        # Title
        title = f"Course Analysis Report - Section {section_number}"
        story.append(Paragraph(title, self.styles['CustomTitle']))
        story.append(Spacer(1, 12))
        
        # Course Overview
        story.append(Paragraph("Course Overview", self.styles['CustomHeading']))
        
        overview_data = [
            ['Course Number:', '165'],
            ['Course Title:', course_title],
            ['Section Number:', section_number],
            ['Instructor:', instructor],
            ['Start Date:', start_date if start_date != 'Unknown' else 'Not specified'],
            ['Total Responses:', str(len(section_data))]
        ]
        
        overview_table = Table(overview_data, colWidths=[2*inch, 4*inch])
        overview_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('BACKGROUND', (1, 0), (1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(overview_table)
        story.append(Spacer(1, 20))
        
        # Executive Summary
        story.append(Paragraph("Executive Summary", self.styles['CustomHeading']))
        executive_summary = self.generate_executive_summary(section_data)
        story.append(Paragraph(executive_summary, self.styles['CustomNormal']))
        story.append(Spacer(1, 20))
        
        # Instructor Evaluation
        story.append(Paragraph("Instructor Evaluation", self.styles['CustomHeading']))
        instructor_data = self.analyze_instructor_evaluation(section_data)
        if instructor_data:
            instructor_table = self.create_likert_horizontal_table(instructor_data, 'instructor')
            story.append(instructor_table)
        story.append(Spacer(1, 20))
        
        # Course Components Analysis
        story.append(Paragraph("Course Components Analysis", self.styles['CustomHeading']))
        components_data = self.analyze_course_components(section_data)
        if components_data:
            components_table = self.create_likert_horizontal_table(components_data, 'component')
            story.append(components_table)
        story.append(Spacer(1, 20))
        
        # Course Difficulty
        story.append(Paragraph("Course Difficulty", self.styles['CustomHeading']))
        difficulty_data = self.analyze_question(section_data, 'Q5')
        if difficulty_data and difficulty_data['type'] == 'categorical' and 'distribution' in difficulty_data:
            difficulty_table = self.create_vertical_table_from_data(difficulty_data, 'Q5')
            story.append(difficulty_table)
        story.append(Spacer(1, 20))
        
        # Student Demographics Analysis
        story.append(Paragraph("Student Demographics Analysis", self.styles['CustomHeading']))
        
        # How did you hear about this course?
        story.append(Paragraph("How did you hear about this course?", self.styles['CustomSubHeading']))
        q9_data = self.analyze_question(section_data, 'Q9')
        if q9_data and q9_data['type'] == 'categorical' and 'distribution' in q9_data:
            q9_table = self.create_vertical_table_from_data(q9_data, 'Q9')
            story.append(q9_table)
        story.append(Spacer(1, 12))
        
        # Comments About Course
        story.append(Paragraph("Comments About Course", self.styles['CustomHeading']))
        
        # Q8 - Improvement areas
        story.append(Paragraph("Which parts of the course did you find less helpful / could be improved?", self.styles['CustomSubHeading']))
        q8_data = self.analyze_question(section_data, 'Q8')
        if q8_data:
            if q8_data['type'] == 'text':
                story.append(Paragraph("Responses:", self.styles['CustomNormal']))
                for response in q8_data.get('responses', [])[:5]:  # Show first 5 responses
                    if pd.notna(response) and str(response).strip():
                        story.append(Paragraph(f"• {response}", self.styles['BulletPoint']))
            elif q8_data['type'] == 'categorical' and 'most_common' in q8_data:
                story.append(Paragraph("Most common responses:", self.styles['CustomNormal']))
                for response, count in q8_data['most_common'][:5]:
                    story.append(Paragraph(f"• {response} ({count} responses)", self.styles['BulletPoint']))
        story.append(Spacer(1, 12))
        
        # Q16 - Additional feedback
        story.append(Paragraph("Additional feedback/comments about the course", self.styles['CustomSubHeading']))
        q16_data = self.analyze_question(section_data, 'Q16')
        if q16_data:
            if q16_data['type'] == 'text':
                story.append(Paragraph("Responses:", self.styles['CustomNormal']))
                for response in q16_data.get('responses', [])[:5]:  # Show first 5 responses
                    if pd.notna(response) and str(response).strip():
                        story.append(Paragraph(f"• {response}", self.styles['BulletPoint']))
            elif q16_data['type'] == 'categorical' and 'most_common' in q16_data:
                story.append(Paragraph("Most common responses:", self.styles['CustomNormal']))
                for response, count in q16_data['most_common'][:5]:
                    story.append(Paragraph(f"• {response} ({count} responses)", self.styles['BulletPoint']))
        
        # Build PDF
        doc.build(story)
        return filepath
    
    def generate_executive_summary(self, section_data):
        """Generate executive summary for the section"""
        total_responses = len(section_data)
        
        # Get key strengths and areas for improvement
        strengths = self.extract_key_strengths(section_data)
        improvements = self.extract_areas_for_improvement(section_data)
        
        summary = f"""
        This report analyzes {total_responses} survey responses for Section {section_data['CourseSectionNumber'].iloc[0]} of Course 165: Ethical Hacking Certification Training.
        
        <b>Key Strengths:</b>
        """
        
        for strength in strengths[:3]:  # Top 3 strengths
            description = self.get_strength_description(strength)
            summary += f"<br/>&nbsp;&nbsp;&nbsp;&nbsp;• {strength}: {description}"
        
        summary += "<br/><br/><b>Areas for Improvement:</b>"
        
        for improvement in improvements[:3]:  # Top 3 improvements
            description = self.get_improvement_description(improvement)
            summary += f"<br/>&nbsp;&nbsp;&nbsp;&nbsp;• {improvement}: {description}"
        
        return summary
    
    def analyze_instructor_evaluation(self, section_data):
        """Analyze instructor evaluation questions"""
        instructor_questions = ['Q1_1', 'Q1_2', 'Q1_3', 'Q1_4', 'Q1_5', 'Q1_6']
        results = []
        
        for q in instructor_questions:
            if q in section_data.columns:
                question_text = self.questions.get(q, q)
                responses = section_data[q].dropna()
                
                if len(responses) > 0:
                    # Count responses
                    response_counts = responses.value_counts()
                    total = len(responses)
                    
                    # Calculate percentages
                    percentages = (response_counts / total * 100).round(1)
                    
                    # Get all possible Likert options
                    all_options = self.get_all_response_options(q, question_text, 'instructor')
                    
                    # Create distribution
                    distribution = {}
                    for option in all_options:
                        count = response_counts.get(option, 0)
                        percentage = percentages.get(option, 0.0)
                        distribution[option] = {'count': count, 'percentage': percentage}
                    
                    results.append({
                        'question': question_text,
                        'distribution': distribution,
                        'total_responses': total
                    })
        
        return results
    
    def analyze_course_components(self, section_data):
        """Analyze course component questions"""
        component_questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6']
        results = []
        
        for q in component_questions:
            if q in section_data.columns:
                question_text = self.questions.get(q, q)
                responses = section_data[q].dropna()
                
                if len(responses) > 0:
                    # Count responses
                    response_counts = responses.value_counts()
                    total = len(responses)
                    
                    # Calculate percentages
                    percentages = (response_counts / total * 100).round(1)
                    
                    # Get all possible Likert options
                    all_options = self.get_all_response_options(q, question_text, 'component')
                    
                    # Create distribution
                    distribution = {}
                    for option in all_options:
                        count = response_counts.get(option, 0)
                        percentage = percentages.get(option, 0.0)
                        distribution[option] = {'count': count, 'percentage': percentage}
                    
                    results.append({
                        'question': question_text,
                        'distribution': distribution,
                        'total_responses': total
                    })
        
        return results
    
    def analyze_question(self, section_data, question_id):
        """Analyze a specific question"""
        if question_id not in section_data.columns:
            return None
        
        responses = section_data[question_id].dropna()
        
        if len(responses) == 0:
            return None
        
        # Check if it's a text question or categorical
        if question_id in ['Q8', 'Q16']:
            # Text questions
            text_responses = [str(r) for r in responses if pd.notna(r) and str(r).strip()]
            return {
                'type': 'text',
                'responses': text_responses,
                'total_responses': len(text_responses)
            }
        else:
            # Categorical questions
            response_counts = responses.value_counts()
            total = len(responses)
            percentages = (response_counts / total * 100).round(1)
            
            # Create distribution
            distribution = {}
            for option, count in response_counts.items():
                percentage = percentages[option]
                distribution[option] = {'count': count, 'percentage': percentage}
            
            return {
                'type': 'categorical',
                'distribution': distribution,
                'total_responses': total,
                'most_common': response_counts.head(10).items()
            }
    
    def create_likert_horizontal_table(self, data, question_group):
        """Create horizontal Likert scale table"""
        if not data:
            return None
        
        # Get all possible response options
        all_options = []
        if question_group == 'instructor':
            all_options = ['Strongly Disagree', 'Disagree', 'Neutral', 'Agree', 'Strongly Agree']
        elif question_group == 'component':
            all_options = ['Not useful at all', 'Not very useful', 'Neutral', 'Somewhat useful', 'Very useful']
        
        # Create table data
        table_data = [['Statement'] + all_options + ['Total']]
        
        for item in data:
            question_text = item['question']
            distribution = item['distribution']
            total_responses = item['total_responses']
            
            # Create row
            row = [question_text]
            for option in all_options:
                if option in distribution:
                    count = distribution[option]['count']
                    percentage = distribution[option]['percentage']
                    row.append(f"{count} ({percentage}%)")
                else:
                    row.append("0 (0.0%)")
            
            row.append(str(total_responses))
            table_data.append(row)
        
        # Create table
        col_widths = [3.5*inch] + [0.8*inch] * len(all_options) + [0.6*inch]
        table = Table(table_data, colWidths=col_widths)
        
        # Style the table
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 7),
            ('ALIGN', (0, 1), (0, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        
        return table
    
    def create_vertical_table_from_data(self, data, question_id):
        """Create vertical table from question data"""
        if not data or data['type'] != 'categorical' or 'distribution' not in data:
            return None
        
        question_text = self.questions.get(question_id, question_id)
        distribution = data['distribution']
        
        # Create table data
        table_data = [['Response', 'Count', 'Percentage']]
        
        for option, values in distribution.items():
            count = values['count']
            percentage = values['percentage']
            table_data.append([option, str(count), f"{percentage}%"])
        
        # Create table
        table = Table(table_data, colWidths=[3*inch, 1*inch, 1*inch])
        
        # Style the table
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
            ('ALIGN', (0, 1), (0, -1), 'LEFT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        
        return table
    
    def get_all_response_options(self, question_id, question_text, question_group):
        """Get all possible response options for a question"""
        if question_id == 'Q9' and ('hear about this course' in question_text.lower() or 'please check all that apply' in question_text.lower()):
            return ['UBC Extended Learning website', 'Social media', 'Email newsletter', 'Word of mouth', 'Other']
        elif question_group == 'instructor':
            return ['Strongly Disagree', 'Disagree', 'Neutral', 'Agree', 'Strongly Agree']
        elif question_group == 'component':
            return ['Not useful at all', 'Not very useful', 'Neutral', 'Somewhat useful', 'Very useful']
        else:
            return ['Strongly Disagree', 'Disagree', 'Neutral', 'Agree', 'Strongly Agree']
    
    def extract_key_strengths(self, section_data):
        """Extract key strengths from the data"""
        strengths = []
        
        # Analyze instructor evaluation
        instructor_questions = ['Q1_1', 'Q1_2', 'Q1_3', 'Q1_4', 'Q1_5', 'Q1_6']
        for q in instructor_questions:
            if q in section_data.columns:
                responses = section_data[q].dropna()
                if len(responses) > 0:
                    positive_responses = responses[responses.isin(['Agree', 'Strongly Agree'])]
                    if len(positive_responses) / len(responses) >= 0.7:  # 70% or more positive
                        strengths.append("Excellent Instructor Performance")
                        break
        
        # Analyze course components
        component_questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6']
        positive_components = 0
        for q in component_questions:
            if q in section_data.columns:
                responses = section_data[q].dropna()
                if len(responses) > 0:
                    positive_responses = responses[responses.isin(['Somewhat useful', 'Very useful'])]
                    if len(positive_responses) / len(responses) >= 0.7:
                        positive_components += 1
        
        if positive_components >= 4:
            strengths.append("Strong Course Components")
        
        # Analyze overall satisfaction
        if 'Q3_6' in section_data.columns:
            responses = section_data['Q3_6'].dropna()
            if len(responses) > 0:
                positive_responses = responses[responses.isin(['Agree', 'Strongly Agree'])]
                if len(positive_responses) / len(responses) >= 0.7:
                    strengths.append("High Overall Satisfaction")
        
        return list(set(strengths))  # Remove duplicates
    
    def extract_areas_for_improvement(self, section_data):
        """Extract areas for improvement from the data"""
        improvements = []
        
        # Analyze instructor evaluation
        instructor_questions = ['Q1_1', 'Q1_2', 'Q1_3', 'Q1_4', 'Q1_5', 'Q1_6']
        for q in instructor_questions:
            if q in section_data.columns:
                responses = section_data[q].dropna()
                if len(responses) > 0:
                    negative_responses = responses[responses.isin(['Disagree', 'Strongly Disagree'])]
                    if len(negative_responses) / len(responses) >= 0.3:  # 30% or more negative
                        improvements.append("Instructor Communication Issues")
                        break
        
        # Analyze course components
        component_questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6']
        negative_components = 0
        for q in component_questions:
            if q in section_data.columns:
                responses = section_data[q].dropna()
                if len(responses) > 0:
                    negative_responses = responses[responses.isin(['Not useful at all', 'Not very useful'])]
                    if len(negative_responses) / len(responses) >= 0.3:
                        negative_components += 1
        
        if negative_components >= 3:
            improvements.append("Course Content Issues")
        
        # Analyze overall satisfaction
        if 'Q3_6' in section_data.columns:
            responses = section_data['Q3_6'].dropna()
            if len(responses) > 0:
                negative_responses = responses[responses.isin(['Disagree', 'Strongly Disagree'])]
                if len(negative_responses) / len(responses) >= 0.3:
                    improvements.append("Overall Satisfaction Concerns")
        
        return list(set(improvements))  # Remove duplicates
    
    def get_strength_description(self, strength):
        """Get detailed description for a strength"""
        descriptions = {
            "Excellent Instructor Performance": "Students consistently rated the instructor highly across all evaluation criteria, indicating effective teaching and communication.",
            "Strong Course Components": "Course materials, organization, and content were rated as useful and well-structured by most students.",
            "High Overall Satisfaction": "Students expressed high levels of satisfaction with their overall course experience."
        }
        return descriptions.get(strength, "Positive feedback identified in this area.")
    
    def get_improvement_description(self, improvement):
        """Get detailed description for an improvement area"""
        descriptions = {
            "Instructor Communication Issues": "Some students indicated concerns with instructor communication or teaching effectiveness.",
            "Course Content Issues": "Students identified areas where course materials or content could be improved.",
            "Overall Satisfaction Concerns": "Some students expressed dissatisfaction with their overall course experience."
        }
        return descriptions.get(improvement, "Areas for improvement identified in this category.")
    
    def generate_all_section_reports(self):
        """Generate PDF reports for all sections of Course 165"""
        print("🎯 Course 165 Section Analysis System")
        print("=" * 60)
        print("🚀 Starting automated section analysis for Course 165...")
        
        # Load and clean data
        self.load_and_clean_data()
        
        # Create output directory
        os.makedirs(self.output_dir, exist_ok=True)
        
        generated_files = []
        
        # Generate report for each section
        for section in self.course_165_sections:
            filepath = self.generate_section_report(section)
            if filepath:
                generated_files.append(filepath)
        
        print(f"\n✅ Successfully generated {len(generated_files)} section PDF reports!")
        print(f"📁 Reports saved in: {self.output_dir}/")
        
        return generated_files

def main():
    """Main function to run the analysis"""
    csv_files = [
        "data/Cyber Surveys 2025 - D1 test_September 19, 2025_14.13.csv"
    ]
    
    system = Course165SectionAnalysis(csv_files)
    generated_files = system.generate_all_section_reports()
    
    print(f"\n🎉 Course 165 Section Analysis Complete!")
    print(f"📊 Generated {len(generated_files)} individual section PDF reports")
    print(f"📁 All PDF files saved in: analysis_pdf_reports/")

if __name__ == "__main__":
    main()
