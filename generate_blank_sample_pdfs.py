#!/usr/bin/env python3
"""
Generate blank sample PDFs using the actual PDF generation classes with empty data
This ensures the structure matches exactly what is generated
"""

import os
from survey_analyzer import SurveyAnalysisPDFSystem
from comprehensive_course_section_analysis import ComprehensiveCourseSectionAnalysis

def create_blank_compsci_template_pdf():
    """Create a blank CompSci Template PDF using the actual class with empty data"""
    # Create a mock analysis dictionary with blank/empty data
    blank_analysis = {
        'group_name': '[Instructor Name]',
        'separation_method': 'facilitator',
        'total_responses': 0,
        'courses': ['[Course Title]'],
        'course_numbers': ['[Course Number]'],
        'section_numbers': ['[Section Number]'],
        'course_codes': ['[Course Code]'],
        'responses': {
            # Facilitator questions (Q2_1 through Q2_7) - all blank
            'Q2_1': {
                'question': 'Explained course requirements and learning expectations',
                'type': 'categorical',
                'count': 0,
                'distribution': {
                    'Strongly Agree': 0,
                    'Agree': 0,
                    'Neutral': 0,
                    'Disagree': 0,
                    'Strongly Disagree': 0
                },
                'percentages': {
                    'Strongly Agree': 0,
                    'Agree': 0,
                    'Neutral': 0,
                    'Disagree': 0,
                    'Strongly Disagree': 0
                },
                'most_common': [],
                'responses': []
            },
            'Q2_2': {
                'question': 'Motivated learning',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q2_3': {
                'question': 'Facilitated better comprehension',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q2_4': {
                'question': 'Provided useful feedback on learning progress',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q2_5': {
                'question': 'Showed interest in supporting learning',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q2_6': {
                'question': 'Supported learning journey well',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q2_7': {
                'question': 'Overall, learned a great deal from facilitator',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            # Course questions (Q4_1 through Q4_7) - all blank
            'Q4_1': {
                'question': 'Course content clearly defined expectations',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q4_2': {
                'question': 'Course description accurately reflected content',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q4_3': {
                'question': 'Content presented and organized well',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q4_4': {
                'question': 'Course materials increased knowledge and skills',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q4_5': {
                'question': 'Assignments facilitated learning',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q4_6': {
                'question': 'Overall satisfied with course experience',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q4_7': {
                'question': 'Would recommend this course to others',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            # Component questions (Q6_1 through Q6_5) - all blank
            'Q6_1': {
                'question': 'Usefulness: Lecture videos with slides',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Very useful': 0, 'Somewhat useful': 0, 'Neutral': 0, 'Not very useful': 0, 'Not useful at all': 0},
                'percentages': {'Very useful': 0, 'Somewhat useful': 0, 'Neutral': 0, 'Not very useful': 0, 'Not useful at all': 0},
                'most_common': [],
                'responses': []
            },
            'Q6_2': {
                'question': 'Usefulness: Self-paced slides with transcript',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Very useful': 0, 'Somewhat useful': 0, 'Neutral': 0, 'Not very useful': 0, 'Not useful at all': 0},
                'percentages': {'Very useful': 0, 'Somewhat useful': 0, 'Neutral': 0, 'Not very useful': 0, 'Not useful at all': 0},
                'most_common': [],
                'responses': []
            },
            'Q6_3': {
                'question': 'Usefulness: Lecture video transcripts',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Very useful': 0, 'Somewhat useful': 0, 'Neutral': 0, 'Not very useful': 0, 'Not useful at all': 0},
                'percentages': {'Very useful': 0, 'Somewhat useful': 0, 'Neutral': 0, 'Not very useful': 0, 'Not useful at all': 0},
                'most_common': [],
                'responses': []
            },
            'Q6_4': {
                'question': 'Usefulness: Interactive coding and multiple choice',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Very useful': 0, 'Somewhat useful': 0, 'Neutral': 0, 'Not very useful': 0, 'Not useful at all': 0},
                'percentages': {'Very useful': 0, 'Somewhat useful': 0, 'Neutral': 0, 'Not very useful': 0, 'Not useful at all': 0},
                'most_common': [],
                'responses': []
            },
            'Q6_5': {
                'question': 'Usefulness: Assignments',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Very useful': 0, 'Somewhat useful': 0, 'Neutral': 0, 'Not very useful': 0, 'Not useful at all': 0},
                'percentages': {'Very useful': 0, 'Somewhat useful': 0, 'Neutral': 0, 'Not very useful': 0, 'Not useful at all': 0},
                'most_common': [],
                'responses': []
            },
            # Text questions - empty
            'Q3': {'type': 'text', 'responses': []},
            'Q5': {'type': 'text', 'responses': []},
            'Q12': {'type': 'text', 'responses': []},
            'Q13': {'type': 'text', 'responses': []},
            'Q14': {'type': 'text', 'responses': []},
            'Q15': {'type': 'text', 'responses': []},
            'Q18': {'type': 'text', 'responses': []},
            # Demographics - blank
            'Q7_1': {
                'question': 'Hours per week spent on course',
                'type': 'numeric',
                'count': 0,
                'mean': 0,
                'median': 0,
                'min': 0,
                'max': 0,
                'std': 0
            },
            'Q8_1': {
                'question': 'Times attended office hours',
                'type': 'numeric',
                'count': 0,
                'mean': 0,
                'median': 0,
                'min': 0,
                'max': 0,
                'std': 0
            },
            'Q9': {
                'question': 'Interest in attending office hours',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Very interested': 0, 'Somewhat interested': 0, 'Neutral': 0, 'Not very interested': 0, 'Not interested at all': 0},
                'percentages': {'Very interested': 0, 'Somewhat interested': 0, 'Neutral': 0, 'Not very interested': 0, 'Not interested at all': 0},
                'most_common': [],
                'responses': []
            },
            'Q10': {
                'question': 'Helpfulness of office hours',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Very helpful': 0, 'Somewhat helpful': 0, 'Neutral': 0, 'Not very helpful': 0, 'Not helpful at all': 0},
                'percentages': {'Very helpful': 0, 'Somewhat helpful': 0, 'Neutral': 0, 'Not very helpful': 0, 'Not helpful at all': 0},
                'most_common': [],
                'responses': []
            },
            'Q11': {
                'question': 'Course difficulty level',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Too easy': 0, 'The right level': 0, 'Too difficult': 0},
                'percentages': {'Too easy': 0, 'The right level': 0, 'Too difficult': 0},
                'most_common': [],
                'responses': []
            },
            'Q17': {
                'question': 'Current employment status',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Working full-time': 0, 'Working part-time': 0, 'Unemployed': 0, 'Self-employed': 0, 'Other, please specify': 0},
                'percentages': {'Working full-time': 0, 'Working part-time': 0, 'Unemployed': 0, 'Self-employed': 0, 'Other, please specify': 0},
                'most_common': [],
                'responses': []
            },
            'Q19': {
                'question': 'Years of work experience',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Less than 1 year': 0, '1-2 years': 0, '3-5 years': 0, '5-9 years': 0, '10-14 years': 0, '15+ years': 0},
                'percentages': {'Less than 1 year': 0, '1-2 years': 0, '3-5 years': 0, '5-9 years': 0, '10-14 years': 0, '15+ years': 0},
                'most_common': [],
                'responses': []
            },
            'Q20': {
                'question': 'Motivations for completing course',
                'type': 'categorical',
                'count': 0,
                'distribution': {},
                'percentages': {},
                'most_common': [],
                'responses': []
            },
            'Q21': {
                'question': 'Highest level of education',
                'type': 'categorical',
                'count': 0,
                'distribution': {'High School': 0, 'Diploma or Certificate': 0, 'Associate  and/or Bachelor Degree': 0, 'Applied Master Degree': 0, 'Research-based Master Degree': 0, 'PhD': 0, 'Professional Degree (e.g., Doctor of Medicine, Pharmacy, Law)': 0},
                'percentages': {'High School': 0, 'Diploma or Certificate': 0, 'Associate  and/or Bachelor Degree': 0, 'Applied Master Degree': 0, 'Research-based Master Degree': 0, 'PhD': 0, 'Professional Degree (e.g., Doctor of Medicine, Pharmacy, Law)': 0},
                'most_common': [],
                'responses': []
            },
            'Q22': {
                'question': 'Previous UBC affiliation',
                'type': 'categorical',
                'count': 0,
                'distribution': {},
                'percentages': {},
                'most_common': [],
                'responses': []
            },
            'Q24': {
                'question': 'Open to providing testimonial',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Yes': 0, 'No': 0},
                'percentages': {'Yes': 0, 'No': 0},
                'most_common': [],
                'responses': []
            }
        }
    }
    
    # Create output directory
    output_dir = "sample_pdfs/compsci_template_by_instructor"
    os.makedirs(output_dir, exist_ok=True)
    
    # Create analyzer instance and generate PDF
    analyzer = SurveyAnalysisPDFSystem("dummy.csv", 'facilitator')
    analyzer.output_dir = output_dir
    
    # Generate PDF with blank data
    filepath = analyzer.generate_group_pdf(blank_analysis)
    print(f"✅ Created blank CompSci Template PDF: {filepath}")

def create_blank_comprehensive_section_pdf():
    """Create a blank Comprehensive Section Analysis PDF using the actual class with empty data"""
    # Create a mock analysis dictionary with blank/empty data
    blank_analysis = {
        'course_number': '[Course Number]',
        'course_title': '[Course Title]',
        'section_number': '[Section Number]',
        'total_responses': 0,
        'instructors': ['[Instructor Name]'],
        'start_dates': ['[Start Date]'],
        'responses': {
            # Instructor questions (Q1_1 through Q1_6) - all blank
            'Q1_1': {
                'question': 'The instructor made it clear what students were expected to learn',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q1_2': {
                'question': 'The instructor communicated the subject matter effectively',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q1_3': {
                'question': 'The instructor helped inspire interest in learning the subject matter',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q1_4': {
                'question': 'Overall, evaluation of student learning was fair',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q1_5': {
                'question': 'The instructor showed concern for student learning',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q1_6': {
                'question': 'Overall, the instructor was effective',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            # Course questions (Q3_1 through Q3_7) - all blank
            'Q3_1': {
                'question': 'The course description accurately reflected the content of the course',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q3_2': {
                'question': 'The online course modules were easy to follow',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q3_3': {
                'question': 'The course content is applicable to my career or personal goals',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q3_4': {
                'question': 'The course materials increased my knowledge and skills in the subject matter',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q3_5': {
                'question': 'The course was the right level of difficulty',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q3_6': {
                'question': 'The course pace was appropriate',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            'Q3_7': {
                'question': 'Overall, I was satisfied with the course',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'percentages': {'Strongly Agree': 0, 'Agree': 0, 'Neutral': 0, 'Disagree': 0, 'Strongly Disagree': 0},
                'most_common': [],
                'responses': []
            },
            # Text questions - empty
            'Q2': {'type': 'text', 'responses': []},
            'Q5': {'type': 'text', 'responses': []},
            'Q7': {'type': 'text', 'responses': []},
            'Q8': {'type': 'text', 'responses': []},
            # Demographics - blank
            'Q9': {
                'question': 'How did you hear about this course?',
                'type': 'categorical',
                'count': 0,
                'distribution': {},
                'percentages': {},
                'most_common': [],
                'responses': []
            },
            'Q10': {
                'question': 'If you would like to be contacted by Extended Learning about your experience',
                'type': 'text',
                'responses': []
            },
            'Q11': {
                'question': 'Course strengths',
                'type': 'text',
                'responses': []
            },
            'Q12': {
                'question': 'What is your current employment status?',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Working full-time': 0, 'Working part-time': 0, 'Unemployed': 0, 'Self-employed': 0, 'Other, please specify': 0},
                'percentages': {'Working full-time': 0, 'Working part-time': 0, 'Unemployed': 0, 'Self-employed': 0, 'Other, please specify': 0},
                'most_common': [],
                'responses': []
            },
            'Q13': {
                'question': 'How did you fund your tuition?',
                'type': 'categorical',
                'count': 0,
                'distribution': {},
                'percentages': {},
                'most_common': [],
                'responses': []
            },
            'Q14': {
                'question': 'What is your highest level of education?',
                'type': 'categorical',
                'count': 0,
                'distribution': {'High School': 0, 'Diploma or Certificate': 0, 'Associate  and/or Bachelor Degree': 0, 'Applied Master Degree': 0, 'Research-based Master Degree': 0, 'PhD': 0, 'Professional Degree (e.g., Doctor of Medicine, Pharmacy, Law)': 0},
                'percentages': {'High School': 0, 'Diploma or Certificate': 0, 'Associate  and/or Bachelor Degree': 0, 'Applied Master Degree': 0, 'Research-based Master Degree': 0, 'PhD': 0, 'Professional Degree (e.g., Doctor of Medicine, Pharmacy, Law)': 0},
                'most_common': [],
                'responses': []
            },
            'Q15': {
                'question': 'Do you have a previous affiliation with UBC?',
                'type': 'categorical',
                'count': 0,
                'distribution': {},
                'percentages': {},
                'most_common': [],
                'responses': []
            },
            'Q16': {
                'question': 'Additional feedback/comments',
                'type': 'text',
                'responses': []
            },
            'Q17': {
                'question': 'Would you be open to providing a testimonial',
                'type': 'categorical',
                'count': 0,
                'distribution': {'Yes': 0, 'No': 0},
                'percentages': {'Yes': 0, 'No': 0},
                'most_common': [],
                'responses': []
            }
        }
    }
    
    # Create output directory
    output_dir = "sample_pdfs/comprehensive_section_analysis"
    os.makedirs(output_dir, exist_ok=True)
    
    # Create analyzer instance and generate PDF
    analyzer = ComprehensiveCourseSectionAnalysis(["dummy.csv"], filter_sections=None)
    analyzer.base_output_dir = output_dir
    
    # Generate PDF with blank data
    filepath = analyzer.generate_section_pdf(blank_analysis)
    print(f"✅ Created blank Comprehensive Section Analysis PDF: {filepath}")

def main():
    print("=" * 80)
    print("Generating Blank Sample PDFs Using Actual Classes")
    print("=" * 80)
    
    # Create blank CompSci Template PDF
    print("\n1. Creating blank CompSci Template (By Instructor) PDF...")
    try:
        create_blank_compsci_template_pdf()
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Create blank Comprehensive Section Analysis PDF
    print("\n2. Creating blank Comprehensive Section Analysis PDF...")
    try:
        create_blank_comprehensive_section_pdf()
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("✅ Blank Sample PDF Generation Complete!")
    print("=" * 80)
    print("\n📁 Blank sample PDFs are in:")
    print("   - sample_pdfs/compsci_template_by_instructor/")
    print("   - sample_pdfs/comprehensive_section_analysis/")

if __name__ == "__main__":
    main()
