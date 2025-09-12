#!/usr/bin/env python3
"""
Automated Survey Analysis System - PDF Version
Generates professional PDF reports for each course facilitator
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

class SurveyAnalysisPDFSystem:
    def __init__(self, csv_file_path):
        """Initialize the system with CSV file path"""
        self.csv_file_path = csv_file_path
        self.df = None
        self.facilitators = []
        self.questions = self.get_question_mapping()
        self.output_dir = "facilitator_pdf_reports"
        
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
        print("🔄 Loading and cleaning data...")
        
        # Read the CSV file
        self.df = pd.read_csv(self.csv_file_path)
        
        # Remove the first few rows that contain metadata
        self.df = self.df.iloc[2:].reset_index(drop=True)
        
        # Clean column names - remove the ImportId metadata
        self.df.columns = [col.split('"')[0] if '"' in col else col for col in self.df.columns]
        
        print(f"✅ Loaded {len(self.df)} survey responses")
        return self.df
    
    def identify_facilitators(self):
        """Identify unique course facilitators"""
        facilitators = self.df['Q1'].dropna().unique()
        facilitators = [f for f in facilitators if f.strip() != '']
        
        self.facilitators = facilitators
        
        print(f"\n📋 Found {len(facilitators)} unique facilitators:")
        for i, facilitator in enumerate(facilitators, 1):
            count = len(self.df[self.df['Q1'] == facilitator])
            print(f"   {i}. {facilitator} ({count} responses)")
        
        return facilitators
    
    def create_output_directory(self):
        """Create output directory for reports"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            print(f"📁 Created output directory: {self.output_dir}")
    
    def analyze_facilitator_data(self, facilitator):
        """Analyze data for a specific facilitator"""
        facilitator_data = self.df[self.df['Q1'] == facilitator].copy()
        
        if len(facilitator_data) == 0:
            return None
        
        analysis = {
            'facilitator': facilitator,
            'total_responses': len(facilitator_data),
            'courses': facilitator_data['CourseTitle'].dropna().unique().tolist(),
            'course_numbers': facilitator_data['CourseNumber'].dropna().unique().tolist(),
            'section_numbers': facilitator_data['SectionNumber'].dropna().unique().tolist(),
            'course_sections': facilitator_data['CourseSectionNumber'].dropna().unique().tolist(),
            'responses': {}
        }
        
        # Analyze each question
        for q_code, q_desc in self.questions.items():
            if q_code in facilitator_data.columns:
                responses = facilitator_data[q_code].dropna()
                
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
        elif 'interested' in question_text.lower() or 'Q9' in question_text:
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
    
    def generate_facilitator_pdf(self, analysis):
        """Generate PDF report for a facilitator"""
        facilitator_name = analysis['facilitator'].replace(' ', '_').replace(',', '')
        filename = f"{facilitator_name}_Analysis.pdf"
        filepath = os.path.join(self.output_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        story = []
        
        # Title - Instructor Name - Course Section - 2025
        course_section = analysis['courses'][0] if analysis['courses'] else "Course"
        title_text = f"{analysis['facilitator']} - {course_section} - 2025"
        title = Paragraph(title_text, self.styles['CustomTitle'])
        story.append(title)
        story.append(Spacer(1, 12))
        
        # Generation date
        date_text = f"Generated: {datetime.now().strftime('%Y-%m-%d')}"
        story.append(Paragraph(date_text, self.styles['CustomBody']))
        story.append(Spacer(1, 20))
        
        # Overview
        story.append(Paragraph("Overview", self.styles['CustomHeading']))
        
        # Overview as bullet points
        story.append(Paragraph(f"<b>Total Responses:</b> {analysis['total_responses']}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Courses Taught:</b> {', '.join(analysis['courses'])}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Course Numbers:</b> {', '.join(analysis['course_numbers'])}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Section Numbers:</b> {', '.join(analysis['section_numbers'])}", self.styles['BulletPoint']))
        story.append(Paragraph("<b>Response Rate:</b> 100% completion for facilitator identification", self.styles['BulletPoint']))
        
        story.append(Spacer(1, 20))
        
        # Facilitator Performance
        story.append(Paragraph("Facilitator Performance Analysis", self.styles['CustomHeading']))
        facilitator_questions = ['Q2_1', 'Q2_2', 'Q2_3', 'Q2_4', 'Q2_5', 'Q2_6', 'Q2_7']
        
        for q_code in facilitator_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                story.append(Paragraph(data['question'], self.styles['CustomSubHeading']))
                
                if data['type'] == 'categorical':
                    table = self.create_vertical_table_from_data(data, 'categorical')
                    story.append(table)
                    
                    # Calculate positive rating
                    positive_responses = ['Strongly Agree', 'Agree']
                    positive_count = sum(data['distribution'].get(resp, 0) for resp in positive_responses)
                    positive_percentage = (positive_count / data['count']) * 100
                    
                    story.append(Spacer(1, 6))
                    story.append(Spacer(1, 12))
        
        # Additional comments
        if 'Q3' in analysis['responses']:
            story.append(Paragraph("Additional Comments About Facilitator", self.styles['CustomSubHeading']))
            comments = analysis['responses']['Q3']['responses']
            for i, comment in enumerate(comments[:3], 1):
                if comment.strip():
                    # Format longer comments as bullet points
                    if len(comment) > 100:
                        # Split long comments into bullet points
                        sentences = comment.split('. ')
                        for j, sentence in enumerate(sentences[:3], 1):
                            if sentence.strip():
                                bullet_text = f"{sentence.strip()}{'.' if not sentence.endswith('.') else ''}"
                                story.append(Paragraph(bullet_text, self.styles['BulletPoint']))
                    else:
                        story.append(Paragraph(f"\"{comment}\"", self.styles['BulletPoint']))
            story.append(Spacer(1, 12))
        
        # Course Evaluation
        story.append(Paragraph("Course Evaluation Analysis", self.styles['CustomHeading']))
        course_questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6', 'Q4_7']
        
        for q_code in course_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                story.append(Paragraph(data['question'], self.styles['CustomSubHeading']))
                
                if data['type'] == 'categorical':
                    table = self.create_vertical_table_from_data(data, 'categorical')
                    story.append(table)
                    
                    # Calculate positive rating
                    positive_responses = ['Strongly Agree', 'Agree']
                    positive_count = sum(data['distribution'].get(resp, 0) for resp in positive_responses)
                    positive_percentage = (positive_count / data['count']) * 100
                    
                    story.append(Spacer(1, 6))
                    story.append(Spacer(1, 12))
        
        # Additional course comments
        if 'Q5' in analysis['responses']:
            story.append(Paragraph("Additional Comments About Course", self.styles['CustomSubHeading']))
            comments = analysis['responses']['Q5']['responses']
            for i, comment in enumerate(comments[:3], 1):
                if comment.strip():
                    # Format longer comments as bullet points
                    if len(comment) > 100:
                        # Split long comments into bullet points
                        sentences = comment.split('. ')
                        for j, sentence in enumerate(sentences[:3], 1):
                            if sentence.strip():
                                bullet_text = f"{sentence.strip()}{'.' if not sentence.endswith('.') else ''}"
                                story.append(Paragraph(bullet_text, self.styles['BulletPoint']))
                    else:
                        story.append(Paragraph(f"\"{comment}\"", self.styles['BulletPoint']))
            story.append(Spacer(1, 12))
        
        # Course Components
        story.append(Paragraph("Course Components & Engagement Analysis", self.styles['CustomHeading']))
        component_questions = ['Q6_1', 'Q6_2', 'Q6_3', 'Q6_4', 'Q6_5']
        
        for q_code in component_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                story.append(Paragraph(data['question'], self.styles['CustomSubHeading']))
                
                if data['type'] == 'categorical':
                    table = self.create_vertical_table_from_data(data, 'categorical')
                    story.append(table)
                    
                    # Calculate positive rating
                    positive_responses = ['Very useful', 'Somewhat useful']
                    positive_count = sum(data['distribution'].get(resp, 0) for resp in positive_responses)
                    positive_percentage = (positive_count / data['count']) * 100
                    
                    story.append(Spacer(1, 6))
                    story.append(Spacer(1, 12))
        
        # Numeric questions
        for q_code in ['Q7_1', 'Q8_1']:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                story.append(Paragraph(data['question'], self.styles['CustomSubHeading']))
                table = self.create_vertical_table_from_data(data, 'numeric')
                story.append(table)
                story.append(Spacer(1, 12))
        
        # Application of learned skills
        if 'Q15' in analysis['responses']:
            story.append(Paragraph("Application of Learned Skills", self.styles['CustomSubHeading']))
            comments = analysis['responses']['Q15']['responses']
            for i, comment in enumerate(comments[:3], 1):
                if comment.strip():
                    # Format longer comments as bullet points
                    if len(comment) > 100:
                        # Split long comments into bullet points
                        sentences = comment.split('. ')
                        for j, sentence in enumerate(sentences[:3], 1):
                            if sentence.strip():
                                bullet_text = f"{sentence.strip()}{'.' if not sentence.endswith('.') else ''}"
                                story.append(Paragraph(bullet_text, self.styles['BulletPoint']))
                    else:
                        story.append(Paragraph(f"\"{comment}\"", self.styles['BulletPoint']))
            story.append(Spacer(1, 12))
        
        # Testimonial Information
        if 'Q24' in analysis['responses']:
            story.append(Paragraph("Testimonial Information", self.styles['CustomSubHeading']))
            testimonial_data = analysis['responses']['Q24']
            if testimonial_data['type'] == 'categorical':
                # Filter out the question text and import ID entries
                clean_distribution = {k: v for k, v in testimonial_data['distribution'].items() 
                                    if k not in ['Would you be open to providing a testimonial about your experience that we could share with future students?', 
                                                '{"ImportId":"QID35"}']}
                
                yes_count = clean_distribution.get('Yes', 0)
                no_count = clean_distribution.get('No', 0)
                total_responses = yes_count + no_count
                
                if total_responses > 0:
                    story.append(Paragraph(f"<b>Students willing to provide testimonials:</b> {yes_count} out of {total_responses}", self.styles['BulletPoint']))
                    story.append(Paragraph(f"<b>Testimonial response rate:</b> {(yes_count/total_responses)*100:.1f}%", self.styles['BulletPoint']))
                    
                    if yes_count > 0:
                        story.append(Paragraph("<b>Note:</b> Email addresses for testimonial volunteers are not available in this dataset", self.styles['BulletPoint']))
                else:
                    story.append(Paragraph("<b>No testimonial responses available</b>", self.styles['BulletPoint']))
                
                story.append(Spacer(1, 12))
        
        # Demographics
        story.append(Paragraph("Student Demographics Analysis", self.styles['CustomHeading']))
        demo_questions = ['Q17', 'Q19', 'Q20', 'Q21', 'Q22']
        
        for q_code in demo_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                story.append(Paragraph(data['question'], self.styles['CustomSubHeading']))
                
                if data['type'] == 'categorical':
                    table = self.create_vertical_table_from_data(data, 'categorical')
                    story.append(table)
                    story.append(Spacer(1, 12))
        
        # Key Performance Indicators
        story.append(Paragraph("Key Performance Indicators", self.styles['CustomHeading']))
        
        # Calculate KPIs
        facilitator_ratings = []
        for q_code in facilitator_questions:
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                positive_responses = ['Strongly Agree', 'Agree']
                positive_count = sum(data['distribution'].get(resp, 0) for resp in positive_responses)
                positive_percentage = (positive_count / data['count']) * 100
                facilitator_ratings.append(positive_percentage)
        
        avg_facilitator_rating = np.mean(facilitator_ratings) if facilitator_ratings else 0
        
        # Recommendation rate
        recommendation_rate = 0
        if 'Q4_7' in analysis['responses']:
            data = analysis['responses']['Q4_7']
            positive_responses = ['Strongly Agree', 'Agree']
            positive_count = sum(data['distribution'].get(resp, 0) for resp in positive_responses)
            recommendation_rate = (positive_count / data['count']) * 100
        
        # Study time
        avg_study_time = 0
        if 'Q7_1' in analysis['responses']:
            avg_study_time = analysis['responses']['Q7_1']['mean']
        
        kpi_data = [
            ['Metric', 'Value'],
            ['Average Facilitator Rating', f"{avg_facilitator_rating:.1f}%"],
            ['Course Recommendation Rate', f"{recommendation_rate:.1f}%"],
            ['Average Study Time (hours/week)', f"{avg_study_time:.1f}"],
            ['Total Responses', str(analysis['total_responses'])]
        ]
        
        kpi_table = Table(kpi_data, colWidths=[2.5*inch, 2*inch])
        kpi_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black)
        ]))
        
        story.append(kpi_table)
        story.append(Spacer(1, 20))
        
        # Recommendations
        story.append(Paragraph("Recommendations", self.styles['CustomHeading']))
        
        if avg_facilitator_rating >= 80:
            recommendations = [
                "• Maintain the high standard of facilitator performance",
                "• Continue delivering quality education",
                "• Keep the clear explanation of course requirements",
                "• Maintain the supportive learning environment"
            ]
        else:
            recommendations = [
                "• Address significant concerns raised by students",
                "• Review and improve instructional approaches",
                "• Enhance support systems and resources",
                "• Improve clarity and responsiveness"
            ]
        
        for rec in recommendations:
            story.append(Paragraph(rec, self.styles['CustomBody']))
        
        story.append(Spacer(1, 20))
        
        # Build PDF
        doc.build(story)
        print(f"📄 Generated PDF report: {filename}")
        return filepath
    
    def generate_all_pdf_reports(self):
        """Generate PDF reports for all facilitators"""
        print("🚀 Starting automated PDF report generation...")
        
        # Load and clean data
        self.load_and_clean_data()
        
        # Identify facilitators
        self.identify_facilitators()
        
        # Create output directory
        self.create_output_directory()
        
        # Generate PDF reports for each facilitator
        generated_files = []
        for facilitator in self.facilitators:
            print(f"\n📊 Analyzing {facilitator}...")
            analysis = self.analyze_facilitator_data(facilitator)
            if analysis:
                filepath = self.generate_facilitator_pdf(analysis)
                generated_files.append(filepath)
        
        print(f"\n✅ Successfully generated {len(generated_files)} PDF facilitator reports!")
        print(f"📁 Reports saved in: {self.output_dir}/")
        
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
        story.append(Paragraph(f"<b>Unique Facilitators:</b> {len(self.facilitators)}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Courses Covered:</b> {len(self.df['CourseTitle'].dropna().unique())}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Course Numbers:</b> {', '.join(sorted(self.df['CourseNumber'].dropna().unique().astype(str)))}", self.styles['BulletPoint']))
        story.append(Paragraph(f"<b>Total Sections:</b> {len(self.df['SectionNumber'].dropna().unique())}", self.styles['BulletPoint']))
        
        story.append(Spacer(1, 20))
        
        # Facilitator Summary
        story.append(Paragraph("Facilitator Summary", self.styles['CustomHeading']))
        
        facilitator_data = [['Facilitator', 'Responses', 'Courses']]
        for facilitator in self.facilitators:
            count = len(self.df[self.df['Q1'] == facilitator])
            courses = self.df[self.df['Q1'] == facilitator]['CourseTitle'].dropna().unique()
            facilitator_data.append([facilitator, str(count), ', '.join(courses)])
        
        facilitator_table = Table(facilitator_data, colWidths=[2.5*inch, 1*inch, 2*inch])
        facilitator_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black)
        ]))
        
        story.append(facilitator_table)
        story.append(Spacer(1, 20))
        
        # Generated Reports
        story.append(Paragraph("Generated Reports", self.styles['CustomHeading']))
        story.append(Paragraph("Individual PDF reports have been generated for each facilitator:", self.styles['CustomBody']))
        
        for facilitator in self.facilitators:
            filename = f"{facilitator.replace(' ', '_').replace(',', '')}_Analysis.pdf"
            story.append(Paragraph(f"• {facilitator} Analysis ({filename})", self.styles['CustomBody']))
        
        # Build PDF
        doc.build(story)
        print(f"📄 Generated summary PDF: {summary_file}")
        return summary_file

def main():
    """Main function to run the PDF system"""
    print("🎯 Automated Survey Analysis System - PDF Version")
    print("=" * 60)
    
    # Initialize system
    csv_file = "/Users/chhavinayyar/CPP/data/CompSci Template Feb 21 2025_September 11, 2025_17.09.csv"
    system = SurveyAnalysisPDFSystem(csv_file)
    
    # Generate all PDF reports
    generated_files = system.generate_all_pdf_reports()
    
    # Generate summary PDF
    summary_file = system.generate_summary_pdf()
    
    print(f"\n🎉 PDF Analysis Complete!")
    print(f"📊 Generated {len(generated_files)} individual facilitator PDF reports")
    print(f"📋 Generated 1 overall summary PDF report")
    print(f"📁 All PDF files saved in: {system.output_dir}/")

if __name__ == "__main__":
    main()
