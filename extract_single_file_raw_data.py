#!/usr/bin/env python3
"""
Extract Raw Data from a Single CSV File
Extracts CSV data with student identifiers to identify if the same student
left comments across different sections
"""

import pandas as pd
import os
import sys
from datetime import datetime

def find_data_start_row(df):
    """Find the first row that contains actual survey data"""
    for i in range(min(25, len(df))):  # Check first 25 rows max
        row = df.iloc[i]
        
        # Check if this row looks like data (has responses, not metadata)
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
        if sum(data_indicators) >= 2:
            return i
    
    return 0  # If no data row found, assume data starts from beginning

def extract_raw_data(csv_file, output_file=None):
    """Extract raw survey data with identifiers for cross-referencing"""
    
    print(f"🔄 Loading CSV file: {os.path.basename(csv_file)}...")
    
    # Read the CSV file
    df = pd.read_csv(csv_file)
    
    # Auto-detect and clean CSV format
    print("🔍 Auto-detecting CSV format...")
    
    # Find the first row that looks like actual data
    data_start_row = find_data_start_row(df)
    
    if data_start_row > 0:
        print(f"📋 Detected metadata rows: {data_start_row}, removing...")
        df = df.iloc[data_start_row:].reset_index(drop=True)
    
    # Clean column names
    df.columns = [col.split('"')[0] if '"' in col else col for col in df.columns]
    
    # Standardize column names
    column_mapping = {
        'ResponseId': ['ResponseId', 'Response ID', 'response_id', '_recordId'],
        'RecipientEmail': ['RecipientEmail', 'Recipient Email', 'recipient_email', 'Q10'],
        'IPAddress': ['IPAddress', 'IP Address', 'ip_address', 'ipAddress'],
        'CourseSectionNumber': ['CourseSectionNumber', 'Course Section Number', 'course_section_number'],
        'CourseTitle': ['CourseTitle', 'Course Title', 'course_title', 'Course Title'],
        'CourseNumber': ['CourseNumber', 'Course Number', 'course_number'],
        'Instructor': ['Instructor', 'instructor', 'Facilitator', 'facilitator'],
        'Q2': ['Q2'],  # Instructor comments
        'Q8': ['Q8'],  # Less helpful parts
        'Q16': ['Q16'],  # Additional feedback
    }
    
    # Map columns
    for standard_name, possible_names in column_mapping.items():
        for possible_name in possible_names:
            if possible_name in df.columns and standard_name not in df.columns:
                df[standard_name] = df[possible_name]
                break
    
    # Select key columns for export
    export_columns = []
    
    # Identifiers
    if 'ResponseId' in df.columns:
        export_columns.append('ResponseId')
    if 'RecipientEmail' in df.columns:
        export_columns.append('RecipientEmail')
    if 'IPAddress' in df.columns:
        export_columns.append('IPAddress')
    
    # Section information
    if 'CourseSectionNumber' in df.columns:
        export_columns.append('CourseSectionNumber')
    if 'CourseTitle' in df.columns:
        export_columns.append('CourseTitle')
    if 'CourseNumber' in df.columns:
        export_columns.append('CourseNumber')
    if 'Instructor' in df.columns:
        export_columns.append('Instructor')
    
    # Rating columns (Q1_1 through Q1_6 for instructor, Q3_1 through Q3_7 for course)
    rating_columns = []
    for col in df.columns:
        if col.startswith('Q1_') or col.startswith('Q3_') or col.startswith('Q4_'):
            rating_columns.append(col)
    
    export_columns.extend(sorted(rating_columns))
    
    # Comment columns
    if 'Q2' in df.columns:
        export_columns.append('Q2')  # Instructor comments
    if 'Q8' in df.columns:
        export_columns.append('Q8')  # Less helpful parts
    if 'Q16' in df.columns:
        export_columns.append('Q16')  # Additional feedback
    
    # Get all available columns that exist
    available_columns = [col for col in export_columns if col in df.columns]
    
    # Create export dataframe
    export_df = df[available_columns].copy()
    
    # Add a column to flag negative comments
    if 'Q2' in export_df.columns:
        export_df['Has_Negative_Comment_Q2'] = export_df['Q2'].astype(str).str.lower().apply(
            lambda x: any(word in x for word in ['not', 'disappoint', 'poor', 'bad', 'worst', 'terrible', 
                                                  'unprepared', 'distracted', 'disjointed', 'nuisance',
                                                  'could be better', 'needs improvement', 'should not',
                                                  'could not', 'did not', 'was not', 'were not', 'waste'])
            if pd.notna(x) and x.strip() != '' and x.lower() not in ['na', 'n/a', 'none'] else False
        )
    
    if 'Q8' in export_df.columns:
        export_df['Has_Negative_Comment_Q8'] = export_df['Q8'].astype(str).str.lower().apply(
            lambda x: any(word in x for word in ['not', 'less helpful', 'could be improved', 'needs improvement',
                                                  'too long', 'too short', 'boring', 'unclear', 'waste',
                                                  'did not', 'was not', 'were not', 'not helpful'])
            if pd.notna(x) and x.strip() != '' and x.lower() not in ['na', 'n/a', 'none'] else False
        )
    
    if 'Q16' in export_df.columns:
        export_df['Has_Negative_Comment_Q16'] = export_df['Q16'].astype(str).str.lower().apply(
            lambda x: any(word in x for word in ['not', 'disappoint', 'poor', 'bad', 'worst', 'terrible',
                                                  'could be better', 'needs improvement', 'should not',
                                                  'did not', 'was not', 'were not'])
            if pd.notna(x) and x.strip() != '' and x.lower() not in ['na', 'n/a', 'none'] else False
        )
    
    # Determine output filename
    if output_file is None:
        base_name = os.path.splitext(os.path.basename(csv_file))[0]
        output_file = f"data/{base_name}_raw_extract.csv"
    
    # Export to CSV
    export_df.to_csv(output_file, index=False)
    
    print(f"✅ Extracted {len(export_df)} responses")
    print(f"📄 Saved to: {output_file}")
    
    # Print summary statistics
    print("\n📊 Summary Statistics:")
    print(f"   Total responses: {len(export_df)}")
    
    if 'CourseSectionNumber' in export_df.columns:
        sections = export_df['CourseSectionNumber'].dropna().unique()
        print(f"   Unique sections: {len(sections)}")
        for section in sorted(sections):
            count = len(export_df[export_df['CourseSectionNumber'] == section])
            negative_count = len(export_df[
                (export_df['CourseSectionNumber'] == section) &
                ((export_df.get('Has_Negative_Comment_Q2', False)) |
                 (export_df.get('Has_Negative_Comment_Q8', False)) |
                 (export_df.get('Has_Negative_Comment_Q16', False)))
            ])
            marker = f" ({negative_count} negative)" if negative_count > 0 else ""
            print(f"      - {section}: {count} responses{marker}")
    
    if 'RecipientEmail' in export_df.columns:
        emails = export_df['RecipientEmail'].dropna().unique()
        print(f"   Unique emails: {len(emails)}")
    
    if 'ResponseId' in export_df.columns:
        response_ids = export_df['ResponseId'].dropna().unique()
        print(f"   Unique Response IDs: {len(response_ids)}")
    
    if 'IPAddress' in export_df.columns:
        ip_addresses = export_df['IPAddress'].dropna().unique()
        print(f"   Unique IP addresses: {len(ip_addresses)}")
    
    # Check for negative comments
    if 'Has_Negative_Comment_Q2' in export_df.columns:
        negative_q2 = export_df['Has_Negative_Comment_Q2'].sum()
        print(f"   Responses with negative instructor comments (Q2): {negative_q2}")
    
    if 'Has_Negative_Comment_Q8' in export_df.columns:
        negative_q8 = export_df['Has_Negative_Comment_Q8'].sum()
        print(f"   Responses with negative course comments (Q8): {negative_q8}")
    
    if 'Has_Negative_Comment_Q16' in export_df.columns:
        negative_q16 = export_df['Has_Negative_Comment_Q16'].sum()
        print(f"   Responses with negative additional feedback (Q16): {negative_q16}")
    
    # Check for students with responses in multiple sections
    print("\n🔍 Cross-Reference Analysis:")
    
    # By Email
    if 'RecipientEmail' in export_df.columns and 'CourseSectionNumber' in export_df.columns:
        email_sections = export_df[export_df['RecipientEmail'].notna()].groupby('RecipientEmail')['CourseSectionNumber'].nunique()
        multi_section_students = email_sections[email_sections > 1]
        if len(multi_section_students) > 0:
            print(f"\n   📧 Students with responses in multiple sections (by email):")
            for email, section_count in multi_section_students.items():
                student_data = export_df[export_df['RecipientEmail'] == email]
                sections = student_data['CourseSectionNumber'].unique()
                has_negative = student_data[['Has_Negative_Comment_Q2', 'Has_Negative_Comment_Q8', 'Has_Negative_Comment_Q16']].any(axis=1).any()
                negative_marker = " ⚠️ HAS NEGATIVE COMMENTS" if has_negative else ""
                print(f"      {email}: {section_count} sections ({', '.join(map(str, sections))}){negative_marker}")
        else:
            print("   📧 No students found with responses in multiple sections (by email)")
    
    # By ResponseId
    if 'ResponseId' in export_df.columns and 'CourseSectionNumber' in export_df.columns:
        id_sections = export_df[export_df['ResponseId'].notna()].groupby('ResponseId')['CourseSectionNumber'].nunique()
        multi_section_ids = id_sections[id_sections > 1]
        if len(multi_section_ids) > 0:
            print(f"\n   🆔 Response IDs appearing in multiple sections:")
            for response_id, section_count in multi_section_ids.items():
                id_data = export_df[export_df['ResponseId'] == response_id]
                sections = id_data['CourseSectionNumber'].unique()
                has_negative = id_data[['Has_Negative_Comment_Q2', 'Has_Negative_Comment_Q8', 'Has_Negative_Comment_Q16']].any(axis=1).any()
                negative_marker = " ⚠️ HAS NEGATIVE COMMENTS" if has_negative else ""
                print(f"      {response_id}: {section_count} sections ({', '.join(map(str, sections))}){negative_marker}")
        else:
            print("   🆔 No Response IDs found appearing in multiple sections")
    
    # By IP Address
    if 'IPAddress' in export_df.columns and 'CourseSectionNumber' in export_df.columns:
        ip_sections = export_df[export_df['IPAddress'].notna()].groupby('IPAddress')['CourseSectionNumber'].nunique()
        multi_section_ips = ip_sections[ip_sections > 1]
        if len(multi_section_ips) > 0:
            print(f"\n   🌐 IP addresses appearing in multiple sections:")
            for ip, section_count in multi_section_ips.items():
                ip_data = export_df[export_df['IPAddress'] == ip]
                sections = ip_data['CourseSectionNumber'].unique()
                has_negative = ip_data[['Has_Negative_Comment_Q2', 'Has_Negative_Comment_Q8', 'Has_Negative_Comment_Q16']].any(axis=1).any()
                negative_marker = " ⚠️ HAS NEGATIVE COMMENTS" if has_negative else ""
                print(f"      {ip}: {section_count} sections ({', '.join(map(str, sections))}){negative_marker}")
        else:
            print("   🌐 No IP addresses found appearing in multiple sections")
    
    # Show negative comments by section
    print("\n⚠️  Negative Comments by Section:")
    negative_responses = export_df[
        (export_df.get('Has_Negative_Comment_Q2', pd.Series([False]*len(export_df))) == True) |
        (export_df.get('Has_Negative_Comment_Q8', pd.Series([False]*len(export_df))) == True) |
        (export_df.get('Has_Negative_Comment_Q16', pd.Series([False]*len(export_df))) == True)
    ]
    
    if len(negative_responses) > 0:
        for section in sorted(negative_responses['CourseSectionNumber'].dropna().unique()):
            section_responses = negative_responses[negative_responses['CourseSectionNumber'] == section]
            print(f"\n   Section {section}: {len(section_responses)} negative response(s)")
            
            for idx, row in section_responses.iterrows():
                identifiers = []
                if pd.notna(row.get('RecipientEmail')):
                    identifiers.append(f"Email: {row['RecipientEmail']}")
                if pd.notna(row.get('ResponseId')):
                    identifiers.append(f"ID: {row['ResponseId']}")
                if pd.notna(row.get('IPAddress')):
                    identifiers.append(f"IP: {row['IPAddress']}")
                
                print(f"      {' | '.join(identifiers) if identifiers else 'No identifiers'}")
                
                if pd.notna(row.get('Q2')) and row.get('Has_Negative_Comment_Q2', False):
                    comment = str(row['Q2'])[:150]
                    print(f"        Q2: {comment}...")
                
                if pd.notna(row.get('Q8')) and row.get('Has_Negative_Comment_Q8', False):
                    comment = str(row['Q8'])[:150]
                    print(f"        Q8: {comment}...")
                
                if pd.notna(row.get('Q16')) and row.get('Has_Negative_Comment_Q16', False):
                    comment = str(row['Q16'])[:150]
                    print(f"        Q16: {comment}...")
    else:
        print("   No negative comments found.")
    
    return export_df, output_file

def main():
    """Main function"""
    print("🎯 Single File Raw Data Extraction Tool")
    print("=" * 60)
    
    # Get CSV file from command line or use default
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
    else:
        csv_file = "data/Cyber Surveys 2025 - D1 test_January 8, 2026_11.18.csv"
    
    if not os.path.exists(csv_file):
        print(f"❌ CSV file not found: {csv_file}")
        return
    
    # Extract raw data
    export_df, output_file = extract_raw_data(csv_file)
    
    print(f"\n✅ Extraction complete!")
    print(f"📁 Output file: {output_file}")
    print(f"\n💡 You can now open this CSV file to cross-reference responses")
    print(f"   Look for matching emails, Response IDs, or IP addresses across sections")

if __name__ == "__main__":
    main()
