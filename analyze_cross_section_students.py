#!/usr/bin/env python3
"""
Analyze Students Across Multiple Sections and Survey Files
Identifies if the same student (by email/IP/ResponseId) appears in multiple sections
"""

import pandas as pd
import os
import glob
from collections import defaultdict

def load_survey_data(csv_file):
    """Load and clean a survey CSV file"""
    try:
        df = pd.read_csv(csv_file)
        
        # Find data start row
        data_start_row = 0
        for i in range(min(25, len(df))):
            row = df.iloc[i]
            data_indicators = [
                any(str(cell).count('-') == 2 and len(str(cell)) >= 8 for cell in row if pd.notna(cell)),
                any(str(cell).lower() in ['strongly agree', 'agree', 'neutral', 'disagree', 'strongly disagree'] for cell in row if pd.notna(cell)),
                any('@' in str(cell) for cell in row if pd.notna(cell)),
                any(str(cell).startswith('R_') for cell in row if pd.notna(cell))
            ]
            if sum(data_indicators) >= 2:
                data_start_row = i
                break
        
        if data_start_row > 0:
            df = df.iloc[data_start_row:].reset_index(drop=True)
        
        # Clean column names
        df.columns = [col.split('"')[0] if '"' in col else col for col in df.columns]
        
        # Add source file name
        df['SourceFile'] = os.path.basename(csv_file)
        
        return df
    except Exception as e:
        print(f"   ⚠️  Error loading {csv_file}: {e}")
        return None

def identify_negative_comments(row):
    """Identify if a response has negative comments"""
    negative_keywords = [
        'distracted', 'not prepared', 'disjointed', 'nuisance', 'complaining',
        'too theoretical', 'not relevant', 'petty', 'shallow', 'not up to',
        'could be improved', 'less helpful', 'not very useful', 'not useful',
        'too long', 'too short', 'rushed', 'confusing', 'unclear',
        'disagree', 'strongly disagree', 'too easy', 'too difficult'
    ]
    
    comment_fields = ['Q2', 'Q8', 'Q16']
    has_negative = False
    
    for field in comment_fields:
        if field in row and pd.notna(row[field]):
            comment = str(row[field]).lower()
            for keyword in negative_keywords:
                if keyword in comment:
                    has_negative = True
                    break
            if has_negative:
                break
    
    return has_negative

def analyze_cross_section_students(csv_files=None):
    """Analyze students across multiple sections and files"""
    if csv_files is None:
        # Find all Cyber Survey CSV files
        csv_files = glob.glob("data/Cyber Surveys*.csv")
        csv_files.sort()
    
    if not csv_files:
        print("❌ No CSV files found")
        return
    
    print(f"📚 Analyzing {len(csv_files)} survey file(s)...")
    
    all_dataframes = []
    for csv_file in csv_files:
        print(f"   Loading {os.path.basename(csv_file)}...")
        df = load_survey_data(csv_file)
        if df is not None and len(df) > 0:
            all_dataframes.append(df)
    
    if not all_dataframes:
        print("❌ No valid data found")
        return
    
    # Combine all dataframes
    combined_df = pd.concat(all_dataframes, ignore_index=True)
    print(f"\n✅ Combined {len(combined_df)} total responses from {len(all_dataframes)} files")
    
    # Track students by different identifiers
    email_to_responses = defaultdict(list)
    ip_to_responses = defaultdict(list)
    responseid_to_responses = defaultdict(list)
    
    for idx, row in combined_df.iterrows():
        # Track by email
        if 'RecipientEmail' in row and pd.notna(row['RecipientEmail']) and str(row['RecipientEmail']).strip():
            email = str(row['RecipientEmail']).strip()
            email_to_responses[email].append({
                'ResponseId': row.get('ResponseId', 'N/A'),
                'Section': row.get('CourseSectionNumber', 'N/A'),
                'Course': row.get('CourseTitle', 'N/A'),
                'SourceFile': row.get('SourceFile', 'N/A'),
                'HasNegative': identify_negative_comments(row)
            })
        
        # Track by IP
        if 'IPAddress' in row and pd.notna(row['IPAddress']) and str(row['IPAddress']).strip():
            ip = str(row['IPAddress']).strip()
            ip_to_responses[ip].append({
                'ResponseId': row.get('ResponseId', 'N/A'),
                'Section': row.get('CourseSectionNumber', 'N/A'),
                'Course': row.get('CourseTitle', 'N/A'),
                'SourceFile': row.get('SourceFile', 'N/A'),
                'HasNegative': identify_negative_comments(row)
            })
        
        # Track by ResponseId
        if 'ResponseId' in row and pd.notna(row['ResponseId']) and str(row['ResponseId']).strip():
            rid = str(row['ResponseId']).strip()
            responseid_to_responses[rid].append({
                'ResponseId': row.get('ResponseId', 'N/A'),
                'Section': row.get('CourseSectionNumber', 'N/A'),
                'Course': row.get('CourseTitle', 'N/A'),
                'SourceFile': row.get('SourceFile', 'N/A'),
                'HasNegative': identify_negative_comments(row)
            })
    
    # Find students appearing in multiple sections
    print("\n🔍 Analysis Results:")
    print("=" * 60)
    
    # By Email
    multi_section_emails = {email: responses for email, responses in email_to_responses.items() 
                           if len(set(r['Section'] for r in responses)) > 1}
    
    if multi_section_emails:
        print(f"\n📧 Found {len(multi_section_emails)} email(s) appearing in multiple sections:")
        for email, responses in sorted(multi_section_emails.items()):
            sections = set(r['Section'] for r in responses)
            has_negative = any(r['HasNegative'] for r in responses)
            print(f"\n   📧 {email}")
            print(f"      Sections: {', '.join(sorted(sections))}")
            print(f"      Total responses: {len(responses)}")
            print(f"      Has negative comments: {'YES ⚠️' if has_negative else 'No'}")
            for resp in responses:
                print(f"         - {resp['Section']} ({resp['Course']}) - {resp['SourceFile']} {'⚠️ NEGATIVE' if resp['HasNegative'] else ''}")
    else:
        print("\n📧 No emails found appearing in multiple sections")
    
    # By IP Address
    multi_section_ips = {ip: responses for ip, responses in ip_to_responses.items() 
                        if len(set(r['Section'] for r in responses)) > 1}
    
    if multi_section_ips:
        print(f"\n🌐 Found {len(multi_section_ips)} IP address(es) appearing in multiple sections:")
        for ip, responses in sorted(multi_section_ips.items()):
            sections = set(r['Section'] for r in responses)
            has_negative = any(r['HasNegative'] for r in responses)
            print(f"\n   🌐 {ip}")
            print(f"      Sections: {', '.join(sorted(sections))}")
            print(f"      Total responses: {len(responses)}")
            print(f"      Has negative comments: {'YES ⚠️' if has_negative else 'No'}")
            for resp in responses:
                print(f"         - {resp['Section']} ({resp['Course']}) - {resp['SourceFile']} {'⚠️ NEGATIVE' if resp['HasNegative'] else ''}")
    else:
        print("\n🌐 No IP addresses found appearing in multiple sections")
    
    # Students with negative comments
    print(f"\n⚠️  Students with Negative Comments:")
    negative_students = []
    for idx, row in combined_df.iterrows():
        if identify_negative_comments(row):
            student_info = {
                'ResponseId': row.get('ResponseId', 'N/A'),
                'Email': row.get('RecipientEmail', 'N/A'),
                'IP': row.get('IPAddress', 'N/A'),
                'Section': row.get('CourseSectionNumber', 'N/A'),
                'Course': row.get('CourseTitle', 'N/A'),
                'SourceFile': row.get('SourceFile', 'N/A')
            }
            negative_students.append(student_info)
    
    if negative_students:
        print(f"   Found {len(negative_students)} response(s) with negative comments:")
        for student in negative_students:
            print(f"\n   ResponseId: {student['ResponseId']}")
            print(f"   Section: {student['Section']}")
            if student['Email'] != 'N/A' and pd.notna(student['Email']):
                print(f"   Email: {student['Email']}")
            if student['IP'] != 'N/A' and pd.notna(student['IP']):
                print(f"   IP: {student['IP']}")
            print(f"   Source: {student['SourceFile']}")
    else:
        print("   No negative comments found")
    
    # Export detailed results
    output_file = "cross_section_student_analysis.csv"
    export_data = []
    
    for idx, row in combined_df.iterrows():
        export_data.append({
            'ResponseId': row.get('ResponseId', ''),
            'RecipientEmail': row.get('RecipientEmail', ''),
            'IPAddress': row.get('IPAddress', ''),
            'CourseTitle': row.get('CourseTitle', ''),
            'CourseSectionNumber': row.get('CourseSectionNumber', ''),
            'CourseNumber': row.get('CourseNumber', ''),
            'Instructor': row.get('Instructor', ''),
            'RecordedDate': row.get('RecordedDate', ''),
            'SourceFile': row.get('SourceFile', ''),
            'HasNegativeComments': identify_negative_comments(row),
            'Q2': row.get('Q2', ''),
            'Q8': row.get('Q8', ''),
            'Q16': row.get('Q16', '')
        })
    
    export_df = pd.DataFrame(export_data)
    export_df.to_csv(output_file, index=False)
    print(f"\n💾 Detailed results exported to: {output_file}")
    
    return export_df

def main():
    """Main function"""
    print("🔍 Cross-Section Student Analysis Tool")
    print("=" * 60)
    
    # Analyze all Cyber Survey files
    result_df = analyze_cross_section_students()
    
    if result_df is not None:
        print(f"\n✅ Analysis complete!")
        print(f"📁 Check 'cross_section_student_analysis.csv' for detailed data")

if __name__ == "__main__":
    main()
