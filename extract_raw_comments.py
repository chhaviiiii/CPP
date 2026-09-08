#!/usr/bin/env python3
"""
Extract Raw Survey Data with Comments and Student Identifiers
Helps identify if negative comments come from the same student across sections
"""

import pandas as pd
import os
from datetime import datetime

def load_and_clean_data(csv_file):
    """Load CSV and clean metadata rows"""
    print(f"📄 Loading {csv_file}...")
    
    # Read CSV
    df = pd.read_csv(csv_file)
    
    # Find data start row
    data_start_row = find_data_start_row(df)
    
    if data_start_row > 0:
        print(f"📋 Removing {data_start_row} metadata rows...")
        df = df.iloc[data_start_row:].reset_index(drop=True)
    
    # Clean column names
    df.columns = [col.split('"')[0] if '"' in col else col for col in df.columns]
    
    return df

def find_data_start_row(df):
    """Find the first row that contains actual survey data"""
    for i in range(min(25, len(df))):
        row = df.iloc[i]
        
        # Check if this row looks like data
        data_indicators = [
            any(str(cell).count('-') == 2 and len(str(cell)) >= 8 for cell in row if pd.notna(cell)),
            any(str(cell).lower() in ['strongly agree', 'agree', 'neutral', 'disagree', 'strongly disagree'] for cell in row if pd.notna(cell)),
            any('@' in str(cell) for cell in row if pd.notna(cell)),
            any(str(cell).startswith('R_') for cell in row if pd.notna(cell))  # ResponseId pattern
        ]
        
        if sum(data_indicators) >= 2:
            return i
    
    return 0

def identify_negative_comments(row):
    """Identify if a response has negative comments"""
    negative_keywords = [
        'distracted', 'not prepared', 'disjointed', 'nuisance', 'complaining',
        'too theoretical', 'not relevant', 'petty', 'shallow', 'not up to',
        'could be improved', 'less helpful', 'not very useful', 'not useful',
        'too long', 'too short', 'rushed', 'confusing', 'unclear',
        'disagree', 'strongly disagree', 'too easy', 'too difficult',
        'not satisfied', 'would not recommend'
    ]
    
    # Check comment fields
    comment_fields = ['Q2', 'Q8', 'Q16']
    has_negative = False
    negative_fields = []
    
    for field in comment_fields:
        if field in row and pd.notna(row[field]):
            comment = str(row[field]).lower()
            for keyword in negative_keywords:
                if keyword in comment:
                    has_negative = True
                    negative_fields.append(field)
                    break
    
    # Also check Likert scale responses for negative ratings
    if 'Q1_4' in row and pd.notna(row['Q1_4']):
        if 'disagree' in str(row['Q1_4']).lower():
            has_negative = True
            negative_fields.append('Q1_4')
    
    if 'Q3_6' in row and pd.notna(row['Q3_6']):
        if 'disagree' in str(row['Q3_6']).lower() or 'neutral' in str(row['Q3_6']).lower():
            has_negative = True
            negative_fields.append('Q3_6')
    
    return has_negative, negative_fields

def extract_comments_data(csv_file, output_file=None):
    """Extract raw data with comments and identifiers"""
    df = load_and_clean_data(csv_file)
    
    print(f"✅ Loaded {len(df)} responses")
    
    # Select relevant columns
    identifier_cols = ['ResponseId', 'RecipientEmail', 'IPAddress', 'RecordedDate']
    course_cols = ['CourseTitle', 'CourseSectionNumber', 'CourseNumber', 'SectionNumber', 'Instructor']
    comment_cols = ['Q2', 'Q8', 'Q16']  # Main comment fields
    rating_cols = ['Q1_1', 'Q1_2', 'Q1_3', 'Q1_4', 'Q1_5', 'Q1_6',  # Instructor ratings
                   'Q3_1', 'Q3_2', 'Q3_3', 'Q3_4', 'Q3_5', 'Q3_6', 'Q3_7']  # Course ratings
    
    # Get all available columns
    available_cols = []
    for col_group in [identifier_cols, course_cols, comment_cols, rating_cols]:
        for col in col_group:
            if col in df.columns:
                available_cols.append(col)
    
    # Create subset dataframe
    result_df = df[available_cols].copy()
    
    # Add negative comment flag
    negative_info = result_df.apply(identify_negative_comments, axis=1)
    result_df['HasNegativeComments'] = [info[0] for info in negative_info]
    result_df['NegativeFields'] = [', '.join(info[1]) for info in negative_info]
    
    # Clean up comment fields for readability (truncate very long comments)
    for col in comment_cols:
        if col in result_df.columns:
            result_df[col] = result_df[col].apply(
                lambda x: str(x)[:500] + '...' if pd.notna(x) and len(str(x)) > 500 else x
            )
    
    # Sort by CourseSectionNumber, then by HasNegativeComments (negative first)
    if 'CourseSectionNumber' in result_df.columns:
        result_df = result_df.sort_values(
            ['CourseSectionNumber', 'HasNegativeComments'],
            ascending=[True, False]
        )
    
    # Generate output filename if not provided
    if output_file is None:
        base_name = os.path.splitext(os.path.basename(csv_file))[0]
        output_file = f"raw_comments_{base_name}.csv"
    
    # Save to CSV
    result_df.to_csv(output_file, index=False)
    print(f"💾 Saved extracted data to: {output_file}")
    
    # Print summary
    print("\n📊 Summary:")
    print(f"   Total responses: {len(result_df)}")
    print(f"   Responses with negative comments: {result_df['HasNegativeComments'].sum()}")
    
    if 'CourseSectionNumber' in result_df.columns:
        print(f"\n📋 By Section:")
        for section in result_df['CourseSectionNumber'].dropna().unique():
            section_df = result_df[result_df['CourseSectionNumber'] == section]
            negative_count = section_df['HasNegativeComments'].sum()
            print(f"   {section}: {len(section_df)} responses ({negative_count} with negative comments)")
    
    # Check for duplicate students across sections
    print(f"\n🔍 Checking for students appearing in multiple sections...")
    if 'RecipientEmail' in result_df.columns:
        email_counts = result_df['RecipientEmail'].value_counts()
        multi_section_emails = email_counts[email_counts > 1].index.tolist()
        if multi_section_emails:
            print(f"   Found {len(multi_section_emails)} email(s) appearing in multiple sections:")
            for email in multi_section_emails[:10]:  # Show first 10
                email_responses = result_df[result_df['RecipientEmail'] == email]
                sections = email_responses['CourseSectionNumber'].dropna().unique()
                negative = email_responses['HasNegativeComments'].sum() > 0
                print(f"      {email}: {len(email_responses)} responses in sections {list(sections)} {'(HAS NEGATIVE COMMENTS)' if negative else ''}")
        else:
            print("   No emails found appearing in multiple sections")
    
    if 'IPAddress' in result_df.columns:
        ip_counts = result_df['IPAddress'].value_counts()
        multi_section_ips = ip_counts[ip_counts > 1].index.tolist()
        if multi_section_ips:
            print(f"\n   Found {len(multi_section_ips)} IP address(es) appearing in multiple sections:")
            for ip in multi_section_ips[:10]:  # Show first 10
                ip_responses = result_df[result_df['IPAddress'] == ip]
                sections = ip_responses['CourseSectionNumber'].dropna().unique()
                negative = ip_responses['HasNegativeComments'].sum() > 0
                print(f"      {ip}: {len(ip_responses)} responses in sections {list(sections)} {'(HAS NEGATIVE COMMENTS)' if negative else ''}")
    
    # Show negative comments summary
    negative_df = result_df[result_df['HasNegativeComments'] == True]
    if len(negative_df) > 0:
        print(f"\n⚠️  Responses with Negative Comments:")
        for idx, row in negative_df.iterrows():
            print(f"\n   ResponseId: {row.get('ResponseId', 'N/A')}")
            if 'CourseSectionNumber' in row:
                print(f"   Section: {row['CourseSectionNumber']}")
            if 'RecipientEmail' in row and pd.notna(row['RecipientEmail']):
                print(f"   Email: {row['RecipientEmail']}")
            print(f"   Negative fields: {row.get('NegativeFields', 'N/A')}")
            if 'Q2' in row and pd.notna(row['Q2']):
                comment = str(row['Q2'])[:200]
                print(f"   Q2 (Instructor comment): {comment}...")
            if 'Q8' in row and pd.notna(row['Q8']):
                comment = str(row['Q8'])[:200]
                print(f"   Q8 (Less helpful): {comment}...")
            if 'Q16' in row and pd.notna(row['Q16']):
                comment = str(row['Q16'])[:200]
                print(f"   Q16 (Additional feedback): {comment}...")
    
    return result_df, output_file

def main():
    """Main function"""
    print("🔍 Raw Comments Extraction Tool")
    print("=" * 60)
    
    # Process the January 6 CSV file
    csv_file = "data/Cyber Surveys 2025 - D1 test_January 6, 2026_00.05.csv"
    
    if not os.path.exists(csv_file):
        print(f"❌ CSV file not found: {csv_file}")
        return
    
    result_df, output_file = extract_comments_data(csv_file)
    
    print(f"\n✅ Extraction complete!")
    print(f"📁 Output file: {output_file}")
    print(f"\n💡 Tip: Open the CSV file in Excel/Google Sheets to:")
    print(f"   - Filter by 'HasNegativeComments' = True to see all negative comments")
    print(f"   - Sort by 'RecipientEmail' or 'IPAddress' to find duplicate students")
    print(f"   - Compare 'ResponseId' across sections to identify patterns")

if __name__ == "__main__":
    main()
