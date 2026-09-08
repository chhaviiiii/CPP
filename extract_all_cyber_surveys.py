#!/usr/bin/env python3
"""
Extract All Cyber Survey Data for Cross-Referencing Across Files
Extracts CSV data from all Cyber Survey files to identify if the same student
left comments across different sections/files
"""

import pandas as pd
import os
import glob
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

def load_and_clean_csv(csv_file):
    """Load and clean a single CSV file"""
    print(f"   📄 Loading {os.path.basename(csv_file)}...")
    
    # Read the CSV file
    df = pd.read_csv(csv_file)
    
    # Find the first row that looks like actual data
    data_start_row = find_data_start_row(df)
    
    if data_start_row > 0:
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
    
    # Add source file column
    df['SourceFile'] = os.path.basename(csv_file)
    
    return df

def extract_all_cyber_surveys(data_dir="data", output_file=None):
    """Extract data from all Cyber Survey CSV files"""
    
    print("🔍 Finding all Cyber Survey files...")
    
    # Find all Cyber Survey CSV files
    cyber_files = glob.glob(os.path.join(data_dir, "Cyber Surveys*.csv"))
    
    if not cyber_files:
        print(f"❌ No Cyber Survey files found in {data_dir}/")
        return None, None
    
    print(f"✅ Found {len(cyber_files)} Cyber Survey file(s)")
    
    # Load all files
    all_dfs = []
    for csv_file in cyber_files:
        try:
            df = load_and_clean_csv(csv_file)
            all_dfs.append(df)
        except Exception as e:
            print(f"   ⚠️  Error loading {os.path.basename(csv_file)}: {e}")
    
    if not all_dfs:
        print("❌ No files could be loaded")
        return None, None
    
    # Combine all dataframes
    print("\n🔄 Combining all data...")
    combined_df = pd.concat(all_dfs, ignore_index=True)
    
    # Select key columns for export
    export_columns = []
    
    # Identifiers
    identifier_cols = ['ResponseId', 'RecipientEmail', 'IPAddress', 'SourceFile']
    for col in identifier_cols:
        if col in combined_df.columns:
            export_columns.append(col)
    
    # Section information
    section_cols = ['CourseSectionNumber', 'CourseTitle', 'CourseNumber', 'Instructor']
    for col in section_cols:
        if col in combined_df.columns:
            export_columns.append(col)
    
    # Rating columns (Q1_1 through Q1_6 for instructor, Q3_1 through Q3_7 for course)
    rating_columns = []
    for col in combined_df.columns:
        if col.startswith('Q1_') or col.startswith('Q3_') or col.startswith('Q4_'):
            rating_columns.append(col)
    
    export_columns.extend(sorted(rating_columns))
    
    # Comment columns
    comment_cols = ['Q2', 'Q8', 'Q16']
    for col in comment_cols:
        if col in combined_df.columns:
            export_columns.append(col)
    
    # Get all available columns that exist
    available_columns = [col for col in export_columns if col in combined_df.columns]
    
    # Create export dataframe
    export_df = combined_df[available_columns].copy()
    
    # Add columns to flag negative comments
    if 'Q2' in export_df.columns:
        export_df['Has_Negative_Comment_Q2'] = export_df['Q2'].astype(str).str.lower().apply(
            lambda x: any(word in x for word in ['not', 'disappoint', 'poor', 'bad', 'worst', 'terrible', 
                                                  'unprepared', 'distracted', 'disjointed', 'nuisance',
                                                  'could be better', 'needs improvement', 'should not',
                                                  'could not', 'did not', 'was not', 'were not'])
            if pd.notna(x) and x.strip() != '' and x.lower() not in ['na', 'n/a', 'none'] else False
        )
    
    if 'Q8' in export_df.columns:
        export_df['Has_Negative_Comment_Q8'] = export_df['Q8'].astype(str).str.lower().apply(
            lambda x: any(word in x for word in ['not', 'less helpful', 'could be improved', 'needs improvement',
                                                  'too long', 'too short', 'boring', 'unclear', 'waste',
                                                  'did not', 'was not', 'were not'])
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
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"data/All_Cyber_Surveys_Raw_Extract_{timestamp}.csv"
    
    # Export to CSV
    export_df.to_csv(output_file, index=False)
    
    print(f"✅ Extracted {len(export_df)} total responses from {len(cyber_files)} file(s)")
    print(f"📄 Saved to: {output_file}")
    
    # Print summary statistics
    print("\n📊 Summary Statistics:")
    print(f"   Total responses: {len(export_df)}")
    
    if 'CourseSectionNumber' in export_df.columns:
        sections = export_df['CourseSectionNumber'].dropna().unique()
        print(f"   Unique sections: {len(sections)}")
        section_counts = export_df['CourseSectionNumber'].value_counts()
        for section, count in section_counts.head(10).items():
            print(f"      - {section}: {count} responses")
        if len(section_counts) > 10:
            print(f"      ... and {len(section_counts) - 10} more sections")
    
    if 'RecipientEmail' in export_df.columns:
        emails = export_df['RecipientEmail'].dropna()
        unique_emails = emails.unique()
        print(f"   Unique emails: {len(unique_emails)} (out of {len(emails)} responses with email)")
    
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
    
    # Find students with responses in multiple sections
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
    
    # Find students with negative comments across sections
    print("\n⚠️  Students with Negative Comments:")
    negative_responses = export_df[
        (export_df.get('Has_Negative_Comment_Q2', pd.Series([False]*len(export_df))) == True) |
        (export_df.get('Has_Negative_Comment_Q8', pd.Series([False]*len(export_df))) == True) |
        (export_df.get('Has_Negative_Comment_Q16', pd.Series([False]*len(export_df))) == True)
    ]
    
    if len(negative_responses) > 0:
        print(f"   Found {len(negative_responses)} responses with negative comments")
        for idx, row in negative_responses.iterrows():
            identifiers = []
            if pd.notna(row.get('RecipientEmail')):
                identifiers.append(f"Email: {row['RecipientEmail']}")
            if pd.notna(row.get('ResponseId')):
                identifiers.append(f"ID: {row['ResponseId']}")
            if pd.notna(row.get('IPAddress')):
                identifiers.append(f"IP: {row['IPAddress']}")
            
            section = row.get('CourseSectionNumber', 'Unknown')
            identifier_str = " | ".join(identifiers) if identifiers else "No identifiers"
            print(f"      Section {section}: {identifier_str}")
    
    return export_df, output_file

def main():
    """Main function"""
    print("🎯 All Cyber Surveys Raw Data Extraction Tool")
    print("=" * 60)
    
    # Extract data from all Cyber Survey files
    export_df, output_file = extract_all_cyber_surveys()
    
    if export_df is not None:
        print(f"\n✅ Extraction complete!")
        print(f"📁 Output file: {output_file}")
        print(f"\n💡 You can now open this CSV file to cross-reference responses")
        print(f"   Look for matching emails, Response IDs, or IP addresses across sections")
        print(f"   The 'Has_Negative_Comment_*' columns flag responses with negative comments")

if __name__ == "__main__":
    main()

