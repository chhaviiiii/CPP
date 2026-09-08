#!/usr/bin/env python3
"""
Instructor Section Analysis System
Organizes survey data by Instructor, then by Section
Generates PDF reports in the format specified by the user
Creates folder structure: instructor_name/section_number/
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
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_JUSTIFY, TA_CENTER

class InstructorSectionAnalysis:
    def __init__(self, csv_file, schedule_csv=None):
        """Initialize the system with CSV file path"""
        self.csv_file = csv_file
        self.schedule_csv = schedule_csv  # Path to schedule CSV with start/end dates
        self.df = None
        self.instructor_sections = {}  # Will contain {instructor: {section: data}}
        self.base_output_dir = "instructor_section_reports"
        self.schedule_df = None
        
        # Load schedule if provided
        if self.schedule_csv and os.path.exists(self.schedule_csv):
            try:
                self.schedule_df = pd.read_csv(self.schedule_csv)
            except:
                self.schedule_df = None
        
        # PDF styles
        self.styles = getSampleStyleSheet()
        self.setup_custom_styles()
        
    def setup_custom_styles(self):
        """Setup custom styles for PDF generation"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=14,
            spaceAfter=20,
            alignment=TA_LEFT,
            textColor=colors.black,
            fontName='Helvetica-Bold'
        ))
        
        # Heading style
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading1'],
            fontSize=12,
            spaceAfter=10,
            spaceBefore=12,
            textColor=colors.black,
            fontName='Helvetica-Bold'
        ))
        
        # Sub-heading style
        self.styles.add(ParagraphStyle(
            name='CustomSubHeading',
            parent=self.styles['Heading2'],
            fontSize=10,
            spaceAfter=6,
            spaceBefore=8,
            textColor=colors.darkgrey
        ))
        
        # Body text style
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['Normal'],
            fontSize=9,
            spaceAfter=4,
            alignment=TA_LEFT,
            textColor=colors.black
        ))
        
        # Small text style
        self.styles.add(ParagraphStyle(
            name='SmallText',
            parent=self.styles['Normal'],
            fontSize=8,
            spaceAfter=3,
            textColor=colors.darkgrey
        ))
    
    def load_and_clean_data(self):
        """Load and clean data from CSV file"""
        print("🔄 Loading and cleaning data...")
        
        # Read the CSV file
        self.df = pd.read_csv(self.csv_file)
        
        # Auto-detect and clean CSV format
        self.detect_and_clean_csv_format()
        
        # Standardize columns
        self.standardize_columns()
        
        print(f"✅ Loaded {len(self.df)} survey responses")
        return self.df
    
    def detect_and_clean_csv_format(self):
        """Auto-detect CSV format and clean metadata rows"""
        print("🔍 Auto-detecting CSV format...")
        
        # Find the first row that looks like actual data
        data_start_row = self.find_data_start_row()
        
        if data_start_row > 0:
            print(f"📋 Detected metadata rows: {data_start_row}, removing...")
            self.df = self.df.iloc[data_start_row:].reset_index(drop=True)
        else:
            print("📋 No metadata rows detected, using all data")
    
    def find_data_start_row(self):
        """Find the first row that contains actual survey data"""
        for i in range(min(25, len(self.df))):
            row = self.df.iloc[i]
            if self.is_data_row(row):
                return i
        return 0
    
    def is_data_row(self, row):
        """Check if a row contains actual survey data"""
        data_indicators = [
            any(str(cell).count('-') == 2 and len(str(cell)) >= 8 for cell in row if pd.notna(cell)),
            any(str(cell).lower() in ['strongly agree', 'agree', 'neutral', 'disagree', 'strongly disagree'] for cell in row if pd.notna(cell)),
            any(str(cell).isdigit() and int(cell) > 0 and int(cell) < 100 for cell in row if pd.notna(cell)),
        ]
        return sum(data_indicators) >= 2
    
    def standardize_columns(self):
        """Standardize column names"""
        print("🔧 Standardizing column names...")
        
        # Map Q1 to Instructor if it contains names
        if 'Q1' in self.df.columns:
            sample_q1 = self.df['Q1'].dropna().head(5)
            if len(sample_q1) > 0:
                q1_sample = str(sample_q1.iloc[0]).lower()
                if not any(scale in q1_sample for scale in ['strongly agree', 'agree', 'neutral', 'disagree', 'strongly disagree']):
                    if 'Instructor' not in self.df.columns or self.df['Instructor'].isna().all():
                        self.df['Instructor'] = self.df['Q1']
                        print("✅ Mapped 'Q1' → 'Instructor'")
    
    def identify_instructor_sections(self):
        """Identify unique instructor-section combinations"""
        print("📋 Identifying instructor-section combinations...")
        
        # Filter out rows with missing instructor or section
        valid_data = self.df[
            (self.df['Instructor'].notna()) & 
            (self.df['CourseSectionNumber'].notna())
        ].copy()
        
        if len(valid_data) == 0:
            print("⚠️ No valid instructor-section combinations found!")
            return {}
        
        # Group by instructor and section
        for instructor in valid_data['Instructor'].unique():
            instructor_data = valid_data[valid_data['Instructor'] == instructor]
            
            if instructor not in self.instructor_sections:
                self.instructor_sections[instructor] = {}
            
            for section in instructor_data['CourseSectionNumber'].unique():
                section_data = instructor_data[instructor_data['CourseSectionNumber'] == section]
                self.instructor_sections[instructor][section] = section_data
        
        print(f"✅ Found {len(self.instructor_sections)} instructors")
        total_sections = sum(len(sections) for sections in self.instructor_sections.values())
        print(f"✅ Found {total_sections} instructor-section combinations")
        
        return self.instructor_sections
    
    def analyze_section_data(self, section_data):
        """Analyze data for a specific section"""
        analysis = {
            'total_responses': len(section_data),
            'responses': {}
        }
        
        # Get course metadata
        analysis['course_title'] = section_data['CourseTitle'].iloc[0] if 'CourseTitle' in section_data.columns and not section_data['CourseTitle'].isna().all() else 'N/A'
        analysis['course_number'] = section_data['CourseNumber'].iloc[0] if 'CourseNumber' in section_data.columns and not section_data['CourseNumber'].isna().all() else 'N/A'
        analysis['section_number'] = section_data['CourseSectionNumber'].iloc[0] if 'CourseSectionNumber' in section_data.columns else 'N/A'
        analysis['instructor'] = section_data['Instructor'].iloc[0] if 'Instructor' in section_data.columns else 'N/A'
        
        # Get dates from schedule CSV if available
        analysis['start_date'] = 'N/A'
        analysis['end_date'] = 'N/A'
        
        if self.schedule_df is not None:
            # Try to find dates in schedule CSV
            # section_number might already contain course number (e.g., "0102 - 014")
            # Try multiple formats to match
            section_str = str(analysis['section_number']).strip()
            course_num_str = str(analysis['course_number']).strip()
            
            # Try different formats: "0102-014", "0102 - 014", etc.
            possible_formats = [
                f"{course_num_str}-{section_str}",  # "0102-0102 - 014" (if section includes course)
                f"{course_num_str}-{section_str.split()[-1]}",  # Extract last part if section is "0102 - 014"
                section_str.replace(' ', '-').replace('--', '-'),  # "0102-014" from "0102 - 014"
                section_str.replace(' - ', '-'),  # "0102-014" from "0102 - 014"
            ]
            
            # Also try if section_number already has the format we need
            if '-' in section_str:
                possible_formats.append(section_str.replace(' ', ''))
            
            if 'Course Number & Section' in self.schedule_df.columns:
                schedule_row = None
                for fmt in possible_formats:
                    schedule_row = self.schedule_df[self.schedule_df['Course Number & Section'].str.strip() == fmt]
                    if not schedule_row.empty:
                        break
                if not schedule_row.empty:
                    if 'Start Date' in schedule_row.columns:
                        start_date = schedule_row['Start Date'].iloc[0]
                        if pd.notna(start_date):
                            analysis['start_date'] = str(start_date)
                    if 'End Date' in schedule_row.columns:
                        end_date = schedule_row['End Date'].iloc[0]
                        if pd.notna(end_date):
                            analysis['end_date'] = str(end_date)
        
        # Fallback to SectionStart if schedule CSV doesn't have it
        if analysis['start_date'] == 'N/A' and 'SectionStart' in section_data.columns:
            dates = section_data['SectionStart'].dropna().unique()
            if len(dates) > 0:
                try:
                    date_str = str(dates[0])
                    if len(date_str) >= 10:
                        analysis['start_date'] = date_str[:10]
                    else:
                        analysis['start_date'] = date_str
                except:
                    pass
        
        # Analyze Q2 questions (facilitator questions)
        q2_questions = ['Q2_1', 'Q2_2', 'Q2_3', 'Q2_4', 'Q2_5', 'Q2_6', 'Q2_7']
        for q in q2_questions:
            if q in section_data.columns:
                responses = section_data[q].dropna()
                if len(responses) > 0:
                    response_counts = Counter(responses)
                    total = len(responses)
                    analysis['responses'][q] = {
                        'type': 'categorical',
                        'count': total,
                        'distribution': dict(response_counts),
                        'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                    }
        
        # Analyze Q3 (facilitator comments)
        if 'Q3' in section_data.columns:
            comments = section_data['Q3'].dropna().tolist()
            valid_comments = [c for c in comments if str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none', '']]
            if valid_comments:
                analysis['responses']['Q3'] = {
                    'type': 'text',
                    'comments': valid_comments
                }
        
        # Analyze Q4 questions (course questions)
        q4_questions = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6', 'Q4_7']
        for q in q4_questions:
            if q in section_data.columns:
                responses = section_data[q].dropna()
                if len(responses) > 0:
                    response_counts = Counter(responses)
                    total = len(responses)
                    analysis['responses'][q] = {
                        'type': 'categorical',
                        'count': total,
                        'distribution': dict(response_counts),
                        'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                    }
        
        # Analyze Q5 (course comments)
        if 'Q5' in section_data.columns:
            comments = section_data['Q5'].dropna().tolist()
            valid_comments = [c for c in comments if str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none', '']]
            if valid_comments:
                analysis['responses']['Q5'] = {
                    'type': 'text',
                    'comments': valid_comments
                }
        
        # Analyze Q6 questions (component usefulness)
        q6_questions = ['Q6_1', 'Q6_2', 'Q6_3', 'Q6_4', 'Q6_5']
        for q in q6_questions:
            if q in section_data.columns:
                responses = section_data[q].dropna()
                if len(responses) > 0:
                    response_counts = Counter(responses)
                    total = len(responses)
                    analysis['responses'][q] = {
                        'type': 'categorical',
                        'count': total,
                        'distribution': dict(response_counts),
                        'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                    }
        
        # Analyze Q7_1 (hours per week)
        if 'Q7_1' in section_data.columns:
            hours = pd.to_numeric(section_data['Q7_1'], errors='coerce').dropna()
            if len(hours) > 0:
                analysis['responses']['Q7_1'] = {
                    'type': 'numeric',
                    'count': len(hours),
                    'min': hours.min(),
                    'max': hours.max(),
                    'mean': hours.mean(),
                    'std': hours.std(),
                    'sum': hours.sum()
                }
        
        # Analyze Q8_1 (office hours attendance)
        if 'Q8_1' in section_data.columns:
            attendance = pd.to_numeric(section_data['Q8_1'], errors='coerce').dropna()
            if len(attendance) > 0:
                analysis['responses']['Q8_1'] = {
                    'type': 'numeric',
                    'count': len(attendance),
                    'min': attendance.min(),
                    'max': attendance.max(),
                    'mean': attendance.mean(),
                    'std': attendance.std(),
                    'sum': attendance.sum()
                }
        
        # Analyze Q9 (interest in office hours)
        if 'Q9' in section_data.columns:
            responses = section_data['Q9'].dropna()
            if len(responses) > 0:
                response_counts = Counter(responses)
                total = len(responses)
                analysis['responses']['Q9'] = {
                    'type': 'categorical',
                    'count': total,
                    'distribution': dict(response_counts),
                    'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                }
        
        # Analyze Q10 (helpfulness of office hours)
        if 'Q10' in section_data.columns:
            responses = section_data['Q10'].dropna()
            if len(responses) > 0:
                response_counts = Counter(responses)
                total = len(responses)
                analysis['responses']['Q10'] = {
                    'type': 'categorical',
                    'count': total,
                    'distribution': dict(response_counts),
                    'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                }
        
        # Analyze Q11 (difficulty)
        if 'Q11' in section_data.columns:
            responses = section_data['Q11'].dropna()
            if len(responses) > 0:
                response_counts = Counter(responses)
                total = len(responses)
                analysis['responses']['Q11'] = {
                    'type': 'categorical',
                    'count': total,
                    'distribution': dict(response_counts),
                    'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                }
        
        # Analyze Q12 (strengths)
        if 'Q12' in section_data.columns:
            comments = section_data['Q12'].dropna().tolist()
            valid_comments = [c for c in comments if str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none', '']]
            if valid_comments:
                analysis['responses']['Q12'] = {
                    'type': 'text',
                    'comments': valid_comments
                }
        
        # Analyze Q13 (improvements)
        if 'Q13' in section_data.columns:
            comments = section_data['Q13'].dropna().tolist()
            valid_comments = [c for c in comments if str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none', '']]
            if valid_comments:
                analysis['responses']['Q13'] = {
                    'type': 'text',
                    'comments': valid_comments
                }
        
        # Analyze Q14 (facilitator suggestions)
        if 'Q14' in section_data.columns:
            comments = section_data['Q14'].dropna().tolist()
            valid_comments = [c for c in comments if str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none', '']]
            if valid_comments:
                analysis['responses']['Q14'] = {
                    'type': 'text',
                    'comments': valid_comments
                }
        
        # Analyze Q15 (application)
        if 'Q15' in section_data.columns:
            comments = section_data['Q15'].dropna().tolist()
            valid_comments = [c for c in comments if str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none', '']]
            if valid_comments:
                analysis['responses']['Q15'] = {
                    'type': 'text',
                    'comments': valid_comments
                }
        
        # Analyze Q17 (employment status)
        if 'Q17' in section_data.columns:
            responses = section_data['Q17'].dropna()
            if len(responses) > 0:
                response_counts = Counter(responses)
                total = len(responses)
                analysis['responses']['Q17'] = {
                    'type': 'categorical',
                    'count': total,
                    'distribution': dict(response_counts),
                    'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                }
        
        # Analyze Q18 (job title)
        if 'Q18' in section_data.columns:
            comments = section_data['Q18'].dropna().tolist()
            valid_comments = [c for c in comments if str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none', '']]
            if valid_comments:
                analysis['responses']['Q18'] = {
                    'type': 'text',
                    'comments': valid_comments
                }
        
        # Analyze Q19 (work experience)
        if 'Q19' in section_data.columns:
            responses = section_data['Q19'].dropna()
            if len(responses) > 0:
                response_counts = Counter(responses)
                total = len(responses)
                analysis['responses']['Q19'] = {
                    'type': 'categorical',
                    'count': total,
                    'distribution': dict(response_counts),
                    'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                }
        
        # Analyze Q20 (motivations)
        if 'Q20' in section_data.columns:
            responses = section_data['Q20'].dropna()
            if len(responses) > 0:
                response_counts = Counter(responses)
                total = len(responses)
                analysis['responses']['Q20'] = {
                    'type': 'categorical',
                    'count': total,
                    'distribution': dict(response_counts),
                    'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                }
        
        # Analyze Q21 (education)
        if 'Q21' in section_data.columns:
            responses = section_data['Q21'].dropna()
            if len(responses) > 0:
                response_counts = Counter(responses)
                total = len(responses)
                analysis['responses']['Q21'] = {
                    'type': 'categorical',
                    'count': total,
                    'distribution': dict(response_counts),
                    'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                }
        
        # Analyze Q22 (UBC affiliation)
        if 'Q22' in section_data.columns:
            responses = section_data['Q22'].dropna()
            if len(responses) > 0:
                response_counts = Counter(responses)
                total = len(responses)
                analysis['responses']['Q22'] = {
                    'type': 'categorical',
                    'count': total,
                    'distribution': dict(response_counts),
                    'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                }
        
        # Analyze Q24 (testimonial)
        if 'Q24' in section_data.columns:
            responses = section_data['Q24'].dropna()
            if len(responses) > 0:
                response_counts = Counter(responses)
                total = len(responses)
                analysis['responses']['Q24'] = {
                    'type': 'categorical',
                    'count': total,
                    'distribution': dict(response_counts),
                    'percentages': {k: (v/total)*100 for k, v in response_counts.items()}
                }
        
        return analysis
    
    def create_likert_table(self, analysis, question_codes, question_labels):
        """Create a table for Likert scale questions"""
        # Create header row with Paragraph objects for proper wrapping
        header_style = ParagraphStyle(
            name='TableHeader',
            parent=self.styles['Normal'],
            fontSize=8,
            fontName='Helvetica-Bold',
            alignment=TA_CENTER
        )
        
        table_data = [[
            Paragraph('Field', header_style),
            Paragraph('Strongly Agree', header_style),
            Paragraph('Agree', header_style),
            Paragraph('Neutral', header_style),
            Paragraph('Disagree', header_style),
            Paragraph('Strongly disagree', header_style),
            Paragraph('Total', header_style)
        ]]
        
        # Create a style for statement text that wraps
        statement_style = ParagraphStyle(
            name='TableStatement',
            parent=self.styles['Normal'],
            fontSize=7,
            fontName='Helvetica',
            alignment=TA_LEFT,
            leading=8
        )
        
        # Create a style for data cells
        data_style = ParagraphStyle(
            name='TableData',
            parent=self.styles['Normal'],
            fontSize=7,
            fontName='Helvetica',
            alignment=TA_CENTER,
            leading=8
        )
        
        for q_code, label in zip(question_codes, question_labels):
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    dist = data['distribution']
                    total = data['count']
                    
                    sa = dist.get('Strongly Agree', 0)
                    a = dist.get('Agree', 0)
                    n = dist.get('Neutral', 0)
                    d = dist.get('Disagree', 0)
                    sd = dist.get('Strongly Disagree', 0)
                    
                    sa_pct = (sa/total)*100 if total > 0 else 0
                    a_pct = (a/total)*100 if total > 0 else 0
                    n_pct = (n/total)*100 if total > 0 else 0
                    d_pct = (d/total)*100 if total > 0 else 0
                    sd_pct = (sd/total)*100 if total > 0 else 0
                    
                    table_data.append([
                        Paragraph(label, statement_style),
                        Paragraph(f"{sa_pct:.2f}%<br/>{sa}", data_style),
                        Paragraph(f"{a_pct:.2f}%<br/>{a}", data_style),
                        Paragraph(f"{n_pct:.2f}%<br/>{n}", data_style),
                        Paragraph(f"{d_pct:.2f}%<br/>{d}", data_style),
                        Paragraph(f"{sd_pct:.2f}%<br/>{sd}", data_style),
                        Paragraph(str(total), data_style)
                    ])
        
        if len(table_data) == 1:
            return None
        
        table = Table(table_data, colWidths=[3.0*inch, 0.75*inch, 0.75*inch, 0.75*inch, 0.75*inch, 0.75*inch, 0.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        
        return table
    
    def create_usefulness_table(self, analysis, question_codes, question_labels):
        """Create a table for usefulness questions"""
        # Create header row with Paragraph objects for proper wrapping
        header_style = ParagraphStyle(
            name='TableHeader',
            parent=self.styles['Normal'],
            fontSize=8,
            fontName='Helvetica-Bold',
            alignment=TA_CENTER
        )
        
        table_data = [[
            Paragraph('Field', header_style),
            Paragraph('Very useful', header_style),
            Paragraph('Somewhat useful', header_style),
            Paragraph('Neutral', header_style),
            Paragraph('Not very useful', header_style),
            Paragraph('Not useful at all', header_style),
            Paragraph('Total', header_style)
        ]]
        
        # Create a style for statement text that wraps
        statement_style = ParagraphStyle(
            name='TableStatement',
            parent=self.styles['Normal'],
            fontSize=7,
            fontName='Helvetica',
            alignment=TA_LEFT,
            leading=8
        )
        
        # Create a style for data cells
        data_style = ParagraphStyle(
            name='TableData',
            parent=self.styles['Normal'],
            fontSize=7,
            fontName='Helvetica',
            alignment=TA_CENTER,
            leading=8
        )
        
        for q_code, label in zip(question_codes, question_labels):
            if q_code in analysis['responses']:
                data = analysis['responses'][q_code]
                if data['type'] == 'categorical':
                    dist = data['distribution']
                    total = data['count']
                    
                    vu = dist.get('Very useful', 0)
                    su = dist.get('Somewhat useful', 0)
                    n = dist.get('Neutral', 0)
                    nvu = dist.get('Not very useful', 0)
                    nua = dist.get('Not useful at all', 0)
                    
                    vu_pct = (vu/total)*100 if total > 0 else 0
                    su_pct = (su/total)*100 if total > 0 else 0
                    n_pct = (n/total)*100 if total > 0 else 0
                    nvu_pct = (nvu/total)*100 if total > 0 else 0
                    nua_pct = (nua/total)*100 if total > 0 else 0
                    
                    table_data.append([
                        Paragraph(label, statement_style),
                        Paragraph(f"{vu_pct:.2f}%<br/>{vu}", data_style),
                        Paragraph(f"{su_pct:.2f}%<br/>{su}", data_style),
                        Paragraph(f"{n_pct:.2f}%<br/>{n}", data_style),
                        Paragraph(f"{nvu_pct:.2f}%<br/>{nvu}", data_style),
                        Paragraph(f"{nua_pct:.2f}%<br/>{nua}", data_style),
                        Paragraph(str(total), data_style)
                    ])
        
        if len(table_data) == 1:
            return None
        
        table = Table(table_data, colWidths=[3.0*inch, 0.75*inch, 0.75*inch, 0.75*inch, 0.75*inch, 0.75*inch, 0.5*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
        ]))
        
        return table
    
    def create_categorical_table(self, analysis, question_code, question_label):
        """Create a table for categorical questions"""
        if question_code not in analysis['responses']:
            return None
        
        data = analysis['responses'][question_code]
        if data['type'] != 'categorical':
            return None
        
        dist = data['distribution']
        total = data['count']
        
        # Create styles for table cells
        header_style = ParagraphStyle(
            name='TableHeader',
            parent=self.styles['Normal'],
            fontSize=8,
            fontName='Helvetica-Bold',
            alignment=TA_CENTER
        )
        
        cell_style = ParagraphStyle(
            name='TableCell',
            parent=self.styles['Normal'],
            fontSize=7,
            fontName='Helvetica',
            alignment=TA_LEFT,
            leading=8
        )
        
        table_data = [[
            Paragraph('Field', header_style),
            Paragraph('Choice', header_style),
            Paragraph('Count', header_style)
        ]]
        
        for choice, count in dist.items():
            table_data.append([
                Paragraph(question_label, cell_style),
                Paragraph(str(choice), cell_style),
                Paragraph(str(count), cell_style)
            ])
        
        table = Table(table_data, colWidths=[2.5*inch, 2*inch, 0.8*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ('RIGHTPADDING', (0, 0), (-1, -1), 4),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'TOP')
        ]))
        
        return table
    
    def create_numeric_table(self, analysis, question_code, question_label):
        """Create a table for numeric questions"""
        if question_code not in analysis['responses']:
            return None
        
        data = analysis['responses'][question_code]
        if data['type'] != 'numeric':
            return None
        
        table_data = [
            ['Field', 'Min', 'Max', 'Mean', 'Standard Deviation', 'Variance', 'Responses', 'Sum']
        ]
        
        variance = data['std'] ** 2 if 'std' in data else 0
        
        table_data.append([
            question_label,
            f"{data['min']:.2f}",
            f"{data['max']:.2f}",
            f"{data['mean']:.2f}",
            f"{data['std']:.2f}",
            f"{variance:.2f}",
            str(data['count']),
            f"{data['sum']:.2f}"
        ])
        
        table = Table(table_data, colWidths=[2*inch, 0.7*inch, 0.7*inch, 0.7*inch, 0.9*inch, 0.7*inch, 0.7*inch, 0.7*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE')
        ]))
        
        return table
    
    def generate_section_pdf(self, analysis, instructor_name, section_number):
        """Generate PDF report for a specific section"""
        # Sanitize filenames by removing/replacing invalid characters
        def sanitize_filename(text):
            """Remove characters that are invalid in filenames"""
            if pd.isna(text) or text == 'N/A':
                return 'Unknown'
            # Replace invalid filename characters
            invalid_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
            text = str(text)
            for char in invalid_chars:
                text = text.replace(char, '_')
            # Remove leading/trailing spaces and dots
            text = text.strip(' .')
            return text
        
        # Create directory structure: Instructor Name/Course Name/
        instructor_dir = os.path.join(self.base_output_dir, instructor_name.replace('/', '_').replace('\\', '_'))
        course_title = sanitize_filename(analysis['course_title'])
        course_dir = os.path.join(instructor_dir, course_title)
        os.makedirs(course_dir, exist_ok=True)
        
        # Create filename in format: CourseNumber-SectionNumber-Year-StartDate-EndDate-CourseTitle-InstructorName
        course_number = sanitize_filename(analysis['course_number'])
        section_number = sanitize_filename(analysis['section_number'])
        # Extract just the section number part (e.g., "014" from "0102 - 014")
        section_only = section_number.split('-')[-1].strip() if '-' in section_number else section_number.split()[-1] if ' ' in section_number else section_number
        
        facilitator = sanitize_filename(analysis['instructor'])
        
        # Format dates for filename (yearMonthNameDate format)
        def format_date_for_filename(date_str):
            """Format date string like '18-Mar-2025' to '2025March18'"""
            if date_str == 'N/A':
                return ''
            try:
                for fmt in ['%d-%b-%Y', '%Y-%m-%d', '%m/%d/%Y', '%d-%m-%Y']:
                    try:
                        dt = datetime.strptime(str(date_str), fmt)
                        return dt.strftime('%Y%B%d')
                    except:
                        continue
            except:
                pass
            return ''
        
        start_date_formatted = format_date_for_filename(analysis['start_date'])
        end_date_formatted = format_date_for_filename(analysis['end_date'])
        
        # Extract year from start date or use current year
        year = datetime.now().year
        if analysis['start_date'] != 'N/A':
            try:
                for fmt in ['%d-%b-%Y', '%Y-%m-%d', '%m/%d/%Y', '%d-%m-%Y']:
                    try:
                        dt = datetime.strptime(str(analysis['start_date']), fmt)
                        year = dt.year
                        break
                    except:
                        continue
            except:
                pass
        
        # Build filename (without standalone year - year is already in the date format)
        filename_parts = [course_number, section_only]
        if start_date_formatted:
            filename_parts.append(start_date_formatted)
        if end_date_formatted:
            filename_parts.append(end_date_formatted)
        filename_parts.append(course_title)
        filename_parts.append(facilitator)
        
        filename = '-'.join(filename_parts) + '.pdf'
        filepath = os.path.join(course_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
        story = self.build_report_story(analysis)
        doc.build(story)
        print(f"📄 Generated PDF: {filepath}")
        return filepath
    
    def build_report_story(self, analysis):
        """Build the report story (flowables) for a given analysis. Used by section and combined reports."""
        story = []
        
        # Course Title (removed "Section - Course Number" title)
        story.append(Paragraph(f"CourseTitle: {analysis['course_title']}", self.styles['CustomBody']))
        
        # Course Dates (Start and End)
        if analysis['start_date'] != 'N/A' or analysis['end_date'] != 'N/A':
            # Format dates nicely
            start_formatted = analysis['start_date']
            end_formatted = analysis['end_date']
            
            # Try to parse and format dates if they're in a parseable format
            try:
                if analysis['start_date'] != 'N/A':
                    # Try different date formats
                    for fmt in ['%d-%b-%Y', '%Y-%m-%d', '%m/%d/%Y', '%d-%m-%Y']:
                        try:
                            dt = datetime.strptime(str(analysis['start_date']), fmt)
                            start_formatted = dt.strftime('%B %d, %Y')
                            break
                        except:
                            continue
            except:
                pass
            
            try:
                if analysis['end_date'] != 'N/A':
                    # Try different date formats
                    for fmt in ['%d-%b-%Y', '%Y-%m-%d', '%m/%d/%Y', '%d-%m-%Y']:
                        try:
                            dt = datetime.strptime(str(analysis['end_date']), fmt)
                            end_formatted = dt.strftime('%B %d, %Y')
                            break
                        except:
                            continue
            except:
                pass
            
            date_text = f"Start Date: {start_formatted}"
            if analysis['end_date'] != 'N/A':
                date_text += f" | End Date: {end_formatted}"
            story.append(Paragraph(date_text, self.styles['CustomBody']))
        
        # Course Section Number
        story.append(Paragraph(f"CourseSectionNumber: {analysis['section_number']}", self.styles['CustomBody']))
        story.append(Spacer(1, 10))
        
        # Course Facilitator
        story.append(Paragraph("Course Facilitator", self.styles['CustomHeading']))
        story.append(Paragraph(f"My course facilitator is:\nName: {analysis['instructor']}", self.styles['CustomBody']))
        story.append(Spacer(1, 10))
        
        # Q2 - Facilitator questions
        story.append(Paragraph("Q2 - Throughout the course, the facilitator:", self.styles['CustomHeading']))
        q2_codes = ['Q2_1', 'Q2_2', 'Q2_3', 'Q2_4', 'Q2_5', 'Q2_6', 'Q2_7']
        q2_labels = [
            'Explained course requirements and learning expectations.',
            'Motivated learning.',
            'Facilitated better comprehension.',
            'Provided useful feedback to explain how my learning progressed during this course.',
            'Showed interest in supporting my learning throughout this course.',
            'Supported my learning journey well.',
            'Overall, I learned a great deal from this course facilitator.'
        ]
        q2_table = self.create_likert_table(analysis, q2_codes, q2_labels)
        if q2_table:
            story.append(q2_table)
            story.append(Spacer(1, 10))
        
        # Q3 - Facilitator comments
        if 'Q3' in analysis['responses']:
            story.append(Paragraph("Q3 - Additional comments/feedback related to the course facilitator:", self.styles['CustomHeading']))
            for comment in analysis['responses']['Q3']['comments']:
                story.append(Paragraph(f"• {comment}", self.styles['CustomBody']))
            story.append(Spacer(1, 10))
        
        # Q4 - Course questions
        story.append(Paragraph("Q4 - Course related questions", self.styles['CustomHeading']))
        q4_codes = ['Q4_1', 'Q4_2', 'Q4_3', 'Q4_4', 'Q4_5', 'Q4_6', 'Q4_7']
        q4_labels = [
            'The course content clearly defined expectations for student learning.',
            'The course description accurately reflected the content of the course.',
            'The course content was presented and organized in a manner that helped me understand underlying concepts.',
            'Overall, the course materials increased my knowledge and skills in the subject matter.',
            'The course assignments (readings, assigned problems, videos, quizzes, etc.) facilitated my learning.',
            'Overall, I was satisfied with my experience in this course.',
            'I would recommend this course to others'
        ]
        q4_table = self.create_likert_table(analysis, q4_codes, q4_labels)
        if q4_table:
            story.append(q4_table)
            story.append(Spacer(1, 10))
        
        # Q5 - Course comments
        if 'Q5' in analysis['responses']:
            story.append(Paragraph("Q5 - Additional comments/feedback related to the questions above:", self.styles['CustomHeading']))
            for comment in analysis['responses']['Q5']['comments']:
                story.append(Paragraph(f"• {comment}", self.styles['CustomBody']))
            story.append(Spacer(1, 10))
        
        # Q6 - Component usefulness
        story.append(Paragraph("Q6 - Please rate the usefulness of the following course components:", self.styles['CustomHeading']))
        q6_codes = ['Q6_1', 'Q6_2', 'Q6_3', 'Q6_4', 'Q6_5']
        q6_labels = [
            'Lecture videos with slides and a presenter',
            'Self-paced slides with transcript',
            'Lecture video transcripts (closed captions using YouTube)',
            'Interactive coding and multiple choice questions',
            'Assignments'
        ]
        q6_table = self.create_usefulness_table(analysis, q6_codes, q6_labels)
        if q6_table:
            story.append(q6_table)
            story.append(Spacer(1, 10))
        
        # Q7 - Hours per week
        if 'Q7_1' in analysis['responses']:
            story.append(Paragraph("Q7 - On average, how many hours a week did you spend on the course?", self.styles['CustomHeading']))
            q7_table = self.create_numeric_table(analysis, 'Q7_1', 'hours per week')
            if q7_table:
                story.append(q7_table)
                story.append(Spacer(1, 10))
        
        # Q8 - Office hours attendance
        if 'Q8_1' in analysis['responses']:
            story.append(Paragraph("Q8 - How often did you attend office hours?", self.styles['CustomHeading']))
            q8_table = self.create_numeric_table(analysis, 'Q8_1', 'times over the whole course.')
            if q8_table:
                story.append(q8_table)
                story.append(Spacer(1, 10))
        
        # Q9 - Interest in office hours
        if 'Q9' in analysis['responses']:
            story.append(Paragraph("Q9 - Please rate how interested were you in attending office hours:", self.styles['CustomHeading']))
            q9_table = self.create_categorical_table(analysis, 'Q9', 'Interest Level')
            if q9_table:
                story.append(q9_table)
                story.append(Spacer(1, 10))
        
        # Q10 - Helpfulness of office hours
        if 'Q10' in analysis['responses']:
            story.append(Paragraph("Q10 - If you attended office hours, how helpful did you find them:", self.styles['CustomHeading']))
            q10_table = self.create_categorical_table(analysis, 'Q10', 'Helpfulness')
            if q10_table:
                story.append(q10_table)
                story.append(Spacer(1, 10))
        
        # Q11 - Difficulty
        if 'Q11' in analysis['responses']:
            story.append(Paragraph("Q11 - How would you rate the course in terms of level of difficulty? - Selected Choice", self.styles['CustomHeading']))
            q11_table = self.create_categorical_table(analysis, 'Q11', 'Difficulty Level')
            if q11_table:
                story.append(q11_table)
                story.append(Spacer(1, 10))
        
        # Q12 - Strengths
        if 'Q12' in analysis['responses']:
            story.append(Paragraph("Q12 - Please identify what you consider to be the strengths of this course.", self.styles['CustomHeading']))
            for comment in analysis['responses']['Q12']['comments']:
                story.append(Paragraph(f"• {comment}", self.styles['CustomBody']))
            story.append(Spacer(1, 10))
        
        # Q13 - Improvements
        if 'Q13' in analysis['responses']:
            story.append(Paragraph("Q13 - Please provide suggestions on how this course might be improved.", self.styles['CustomHeading']))
            for comment in analysis['responses']['Q13']['comments']:
                story.append(Paragraph(f"• {comment}", self.styles['CustomBody']))
            story.append(Spacer(1, 10))
        
        # Q14 - Facilitator suggestions
        if 'Q14' in analysis['responses']:
            story.append(Paragraph("Q14 - Do you have any suggestions for what the facilitator could have done differently to further support your learning?", self.styles['CustomHeading']))
            for comment in analysis['responses']['Q14']['comments']:
                story.append(Paragraph(f"• {comment}", self.styles['CustomBody']))
            story.append(Spacer(1, 10))
        
        # Q15 - Application
        if 'Q15' in analysis['responses']:
            story.append(Paragraph("Q15 - How do you envisage applying what you have learned in this course to your current and/or future work? Of the skills taught, which ones do you think will benefit you the most professionally?", self.styles['CustomHeading']))
            for comment in analysis['responses']['Q15']['comments']:
                story.append(Paragraph(f"• {comment}", self.styles['CustomBody']))
            story.append(Spacer(1, 10))
        
        # Q17 - Employment status
        if 'Q17' in analysis['responses']:
            story.append(Paragraph("Q17 - What is your current employment status? - Selected Choice", self.styles['CustomHeading']))
            q17_table = self.create_categorical_table(analysis, 'Q17', 'Employment Status')
            if q17_table:
                story.append(q17_table)
                story.append(Spacer(1, 10))
        
        # Q18 - Job title
        if 'Q18' in analysis['responses']:
            story.append(Paragraph("Q18 - What is your current job title and industry?", self.styles['CustomHeading']))
            for comment in analysis['responses']['Q18']['comments']:
                story.append(Paragraph(f"• {comment}", self.styles['CustomBody']))
            story.append(Spacer(1, 10))
        
        # Q19 - Work experience
        if 'Q19' in analysis['responses']:
            story.append(Paragraph("Q19 - How many years of work experience do you have?", self.styles['CustomHeading']))
            q19_table = self.create_categorical_table(analysis, 'Q19', 'Years of Experience')
            if q19_table:
                story.append(q19_table)
                story.append(Spacer(1, 10))
        
        # Q20 - Motivations
        if 'Q20' in analysis['responses']:
            story.append(Paragraph("Q20 - What were your motivations for completing this course? (select your top three primary motivations): - Selected Choice", self.styles['CustomHeading']))
            q20_table = self.create_categorical_table(analysis, 'Q20', 'Motivations')
            if q20_table:
                story.append(q20_table)
                story.append(Spacer(1, 10))
        
        # Q21 - Education
        if 'Q21' in analysis['responses']:
            story.append(Paragraph("Q21 - What is your highest level of education?", self.styles['CustomHeading']))
            q21_table = self.create_categorical_table(analysis, 'Q21', 'Education Level')
            if q21_table:
                story.append(q21_table)
                story.append(Spacer(1, 10))
        
        # Q22 - UBC affiliation
        if 'Q22' in analysis['responses']:
            story.append(Paragraph("Q22 - Do you have a previous affiliation with UBC, if so, which of the following groups are you a part of (select all that apply)? - Selected Choice", self.styles['CustomHeading']))
            q22_table = self.create_categorical_table(analysis, 'Q22', 'UBC Affiliation')
            if q22_table:
                story.append(q22_table)
                story.append(Spacer(1, 10))
        
        # Q24 - Testimonial
        if 'Q24' in analysis['responses']:
            story.append(Paragraph("Q24 - Would you be open to providing a testimonial about your experience that we could share with future students?", self.styles['CustomHeading']))
            q24_table = self.create_categorical_table(analysis, 'Q24', 'Testimonial Willingness')
            if q24_table:
                story.append(q24_table)
                story.append(Spacer(1, 10))
        
        # End of Report
        story.append(Paragraph("End of Report", self.styles['CustomHeading']))
        return story
    
    def generate_combined_course_report(self, course_title):
        """Combine all sections for a course and generate one PDF with aggregated stats."""
        if self.df is None:
            self.load_and_clean_data()
        filtered = self.df[self.df['CourseTitle'].astype(str).str.strip() == course_title.strip()]
        if filtered.empty:
            print(f"⚠️ No data found for course: {course_title}")
            return None
        analysis = self.analyze_section_data(filtered)
        analysis['section_number'] = 'All Sections'
        analysis['instructor'] = 'All Facilitators'
        # Date range from schedule for this course number
        course_num = str(analysis.get('course_number', '')).strip()
        if self.schedule_df is not None and course_num and 'Course Number & Section' in self.schedule_df.columns:
            schedule_subset = self.schedule_df[self.schedule_df['Course Number & Section'].astype(str).str.strip().str.startswith(course_num + '-')]
            if not schedule_subset.empty and 'Start Date' in schedule_subset.columns and 'End Date' in schedule_subset.columns:
                try:
                    starts = pd.to_datetime(schedule_subset['Start Date'], format='%d-%b-%Y', errors='coerce').dropna()
                    ends = pd.to_datetime(schedule_subset['End Date'], format='%d-%b-%Y', errors='coerce').dropna()
                    if not starts.empty:
                        analysis['start_date'] = starts.min().strftime('%d-%b-%Y')
                    if not ends.empty:
                        analysis['end_date'] = ends.max().strftime('%d-%b-%Y')
                except Exception:
                    pass
        return self.generate_combined_course_pdf(analysis, course_title)
    
    def generate_combined_all_four_report(self):
        """Combine all four courses (Data Visualization, Programming in Python for Data Science, Introduction to Machine Learning, The Data Science Toolbox) into one PDF."""
        COURSE_TITLES = [
            "Data Visualization",
            "Programming in Python for Data Science",
            "Introduction to Machine Learning",
            "The Data Science Toolbox",
        ]
        if self.df is None:
            self.load_and_clean_data()
        filtered = self.df[self.df['CourseTitle'].astype(str).str.strip().isin(COURSE_TITLES)]
        if filtered.empty:
            print("⚠️ No data found for combined all-four report.")
            return None
        analysis = self.analyze_section_data(filtered)
        analysis['course_title'] = 'All Courses (Combined)'
        analysis['course_number'] = 'All'
        analysis['section_number'] = 'All Sections'
        analysis['instructor'] = 'All Facilitators'
        # Date range from schedule across all four course numbers
        if self.schedule_df is not None and 'Course Number & Section' in self.schedule_df.columns:
            try:
                subset = self.schedule_df[
                    self.schedule_df['Course Number & Section'].astype(str).str.strip().str.match(r'^(0101|0102|0103|0104)-')
                ]
                if not subset.empty and 'Start Date' in subset.columns and 'End Date' in subset.columns:
                    starts = pd.to_datetime(subset['Start Date'], format='%d-%b-%Y', errors='coerce').dropna()
                    ends = pd.to_datetime(subset['End Date'], format='%d-%b-%Y', errors='coerce').dropna()
                    if not starts.empty:
                        analysis['start_date'] = starts.min().strftime('%d-%b-%Y')
                    if not ends.empty:
                        analysis['end_date'] = ends.max().strftime('%d-%b-%Y')
            except Exception:
                pass
        return self.generate_combined_course_pdf(analysis, 'All Courses (Combined)')
    
    def generate_combined_course_pdf(self, analysis, course_title):
        """Generate a single PDF for combined course stats."""
        def sanitize_filename(text):
            if pd.isna(text) or text == 'N/A':
                return 'Unknown'
            invalid_chars = ['/', '\\', ':', '*', '?', '"', '<', '>', '|']
            text = str(text)
            for char in invalid_chars:
                text = text.replace(char, '_')
            return text.strip(' .')
        
        course_title_safe = sanitize_filename(course_title)
        course_number = sanitize_filename(analysis.get('course_number', '0102'))
        combined_dir = os.path.join(self.base_output_dir, 'Combined', course_title_safe)
        os.makedirs(combined_dir, exist_ok=True)
        
        def format_date_for_filename(date_str):
            if date_str == 'N/A':
                return ''
            try:
                for fmt in ['%d-%b-%Y', '%Y-%m-%d', '%m/%d/%Y', '%d-%m-%Y']:
                    try:
                        dt = datetime.strptime(str(date_str), fmt)
                        return dt.strftime('%Y%B%d')
                    except Exception:
                        continue
            except Exception:
                pass
            return ''
        
        start_f = format_date_for_filename(analysis.get('start_date', 'N/A'))
        end_f = format_date_for_filename(analysis.get('end_date', 'N/A'))
        parts = [course_number, 'Combined']
        if start_f:
            parts.append(start_f)
        if end_f:
            parts.append(end_f)
        parts.append(course_title_safe)
        parts.append('All Facilitators')
        filename = '-'.join(parts) + '.pdf'
        filepath = os.path.join(combined_dir, filename)
        
        doc = SimpleDocTemplate(filepath, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=72)
        story = self.build_report_story(analysis)
        doc.build(story)
        print(f"📄 Generated combined PDF: {filepath}")
        return filepath
    
    def generate_all_reports(self):
        """Generate all PDF reports organized by instructor and section"""
        print("🚀 Starting instructor-section analysis...")
        
        # Load and clean data
        self.load_and_clean_data()
        
        # Identify instructor-section combinations
        self.identify_instructor_sections()
        
        if not self.instructor_sections:
            print("❌ No instructor-section combinations found!")
            return []
        
        # Create base output directory
        os.makedirs(self.base_output_dir, exist_ok=True)
        
        # Generate PDF reports
        generated_files = []
        total_sections = sum(len(sections) for sections in self.instructor_sections.values())
        current_section = 0
        
        for instructor, sections in self.instructor_sections.items():
            print(f"\n👤 Processing Instructor: {instructor}")
            
            for section_number, section_data in sections.items():
                current_section += 1
                print(f"  📊 Analyzing Section {section_number} ({current_section}/{total_sections})...")
                
                analysis = self.analyze_section_data(section_data)
                
                if analysis['total_responses'] > 0:
                    filepath = self.generate_section_pdf(analysis, instructor, section_number)
                    generated_files.append(filepath)
                else:
                    print(f"  ⚠️ No responses found for Section {section_number}")
        
        print(f"\n✅ Successfully generated {len(generated_files)} section PDF reports!")
        print(f"📁 Reports organized in: {self.base_output_dir}/")
        
        # Generate combined course reports for Data Visualization, Programming in Python for Data Science, Introduction to Machine Learning, and The Data Science Toolbox
        for course_title in ["Data Visualization", "Programming in Python for Data Science", "Introduction to Machine Learning", "The Data Science Toolbox"]:
            print(f"\n📊 Generating combined stats for {course_title}...")
            combined_path = self.generate_combined_course_report(course_title)
            if combined_path:
                generated_files.append(combined_path)
                print(f"✅ Combined {course_title} report saved.")
        
        # Generate one combined report for all four courses
        print(f"\n📊 Generating combined stats for all four courses...")
        all_four_path = self.generate_combined_all_four_report()
        if all_four_path:
            generated_files.append(all_four_path)
            print(f"✅ Combined all four courses report saved.")
        
        return generated_files

def main():
    """Main function to run the analysis"""
    print("🎯 Instructor-Section Analysis System")
    print("=" * 60)
    
    # Initialize system
    csv_file = "/Users/chhavinayyar/CPP/data/CompSci Template Feb 21 2025_January 23, 2026_11.09.csv"
    # Check if schedule CSV exists
    schedule_csv = "data/KCDS, ISPD, DASH, NLP schedules - Sheet1.csv"
    if not os.path.exists(schedule_csv):
        schedule_csv = None
    
    system = InstructorSectionAnalysis(csv_file, schedule_csv=schedule_csv)
    
    # Generate all reports
    generated_files = system.generate_all_reports()
    
    print(f"\n🎉 Analysis Complete!")
    print(f"📊 Generated {len(generated_files)} PDF reports")
    print(f"📁 Reports saved in: {system.base_output_dir}/")

if __name__ == "__main__":
    main()

