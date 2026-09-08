#!/usr/bin/env python3
"""
Generate Cross-Reference Summary Report
Creates an easy-to-read summary of students who appear in multiple sections
and highlights those with negative comments
"""

import pandas as pd
import os
from datetime import datetime

def generate_summary_report(csv_file=None):
    """Generate a summary report from the extracted CSV"""
    
    if csv_file is None:
        # Find the most recent extract file
        extract_files = [f for f in os.listdir("data") if f.startswith("All_Cyber_Surveys_Raw_Extract") or f.endswith("_raw_extract.csv")]
        if not extract_files:
            print("❌ No extract file found. Please run extract_all_cyber_surveys.py first.")
            return
        csv_file = os.path.join("data", sorted(extract_files)[-1])
    
    if not os.path.exists(csv_file):
        print(f"❌ File not found: {csv_file}")
        return
    
    print(f"📄 Loading: {csv_file}")
    df = pd.read_csv(csv_file)
    
    print(f"✅ Loaded {len(df)} responses\n")
    
    # Create summary sections
    summaries = []
    
    # 1. Students with responses in multiple sections (by IP Address)
    print("🔍 Analyzing cross-references...")
    
    if 'IPAddress' in df.columns and 'CourseSectionNumber' in df.columns:
        ip_analysis = df[df['IPAddress'].notna()].copy()
        
        # Group by IP and get unique sections
        ip_sections = ip_analysis.groupby('IPAddress').agg({
            'CourseSectionNumber': lambda x: list(x.dropna().unique()),
            'ResponseId': lambda x: list(x.dropna().unique()),
            'RecipientEmail': lambda x: [e for e in x.dropna().unique() if pd.notna(e)],
            'Has_Negative_Comment_Q2': 'any',
            'Has_Negative_Comment_Q8': 'any',
            'Has_Negative_Comment_Q16': 'any',
            'Q2': lambda x: [str(c) for c in x if pd.notna(c) and str(c).strip() not in ['', 'na', 'n/a']],
            'Q8': lambda x: [str(c) for c in x if pd.notna(c) and str(c).strip() not in ['', 'na', 'n/a']],
            'Q16': lambda x: [str(c) for c in x if pd.notna(c) and str(c).strip() not in ['', 'na', 'n/a']],
        }).reset_index()
        
        ip_sections['SectionCount'] = ip_sections['CourseSectionNumber'].apply(len)
        ip_sections['ResponseCount'] = ip_sections['ResponseId'].apply(len)
        ip_sections['HasNegativeComments'] = (
            ip_sections['Has_Negative_Comment_Q2'] | 
            ip_sections['Has_Negative_Comment_Q8'] | 
            ip_sections['Has_Negative_Comment_Q16']
        )
        
        # Filter to only those with multiple sections
        multi_section_ips = ip_sections[ip_sections['SectionCount'] > 1].copy()
        multi_section_ips = multi_section_ips.sort_values(['HasNegativeComments', 'SectionCount'], ascending=[False, False])
        
        if len(multi_section_ips) > 0:
            summaries.append({
                'title': '🌐 IP Addresses in Multiple Sections',
                'data': multi_section_ips
            })
    
    # 2. Students with responses in multiple sections (by Email)
    if 'RecipientEmail' in df.columns and 'CourseSectionNumber' in df.columns:
        email_analysis = df[df['RecipientEmail'].notna()].copy()
        
        email_sections = email_analysis.groupby('RecipientEmail').agg({
            'CourseSectionNumber': lambda x: list(x.dropna().unique()),
            'ResponseId': lambda x: list(x.dropna().unique()),
            'IPAddress': lambda x: list(x.dropna().unique()),
            'Has_Negative_Comment_Q2': 'any',
            'Has_Negative_Comment_Q8': 'any',
            'Has_Negative_Comment_Q16': 'any',
            'Q2': lambda x: [str(c) for c in x if pd.notna(c) and str(c).strip() not in ['', 'na', 'n/a']],
            'Q8': lambda x: [str(c) for c in x if pd.notna(c) and str(c).strip() not in ['', 'na', 'n/a']],
            'Q16': lambda x: [str(c) for c in x if pd.notna(c) and str(c).strip() not in ['', 'na', 'n/a']],
        }).reset_index()
        
        email_sections['SectionCount'] = email_sections['CourseSectionNumber'].apply(len)
        email_sections['ResponseCount'] = email_sections['ResponseId'].apply(len)
        email_sections['HasNegativeComments'] = (
            email_sections['Has_Negative_Comment_Q2'] | 
            email_sections['Has_Negative_Comment_Q8'] | 
            email_sections['Has_Negative_Comment_Q16']
        )
        
        multi_section_emails = email_sections[email_sections['SectionCount'] > 1].copy()
        multi_section_emails = multi_section_emails.sort_values(['HasNegativeComments', 'SectionCount'], ascending=[False, False])
        
        if len(multi_section_emails) > 0:
            summaries.append({
                'title': '📧 Emails in Multiple Sections',
                'data': multi_section_emails
            })
    
    # Generate readable summary report
    output_file = csv_file.replace('.csv', '_Summary_Report.md')
    
    with open(output_file, 'w', encoding='utf-8') as f:
        # Header
        f.write("# Cross-Reference Summary Report\n\n")
        f.write(f"**Generated:** {datetime.now().strftime('%B %d, %Y at %I:%M %p')}  \n")
        f.write(f"**Source File:** `{os.path.basename(csv_file)}`\n\n")
        f.write("---\n\n")
        
        # Overall statistics - formatted nicely
        f.write("## Overall Statistics\n\n")
        
        f.write("| Metric | Value |\n")
        f.write("|--------|-------|\n")
        f.write(f"| **Total Responses** | {len(df):,} |\n")
        
        if 'CourseSectionNumber' in df.columns:
            unique_sections = df['CourseSectionNumber'].dropna().nunique()
            f.write(f"| **Unique Sections** | {unique_sections} |\n")
        
        if 'Has_Negative_Comment_Q2' in df.columns:
            negative_q2 = df['Has_Negative_Comment_Q2'].sum()
            f.write(f"| **Negative Instructor Comments** | {negative_q2} responses |\n")
        
        if 'Has_Negative_Comment_Q8' in df.columns:
            negative_q8 = df['Has_Negative_Comment_Q8'].sum()
            f.write(f"| **Negative Course Comments** | {negative_q8} responses |\n")
        
        if 'Has_Negative_Comment_Q16' in df.columns:
            negative_q16 = df['Has_Negative_Comment_Q16'].sum()
            f.write(f"| **Negative Additional Feedback** | {negative_q16} responses |\n")
        
        f.write("\n---\n\n")
        
        # Write each summary section
        for summary in summaries:
            # Remove emojis from title
            title = summary['title']
            # Remove common emojis
            title = title.replace('🌐', '').replace('📧', '').replace('🆔', '').strip()
            f.write(f"## {title}\n\n")
            
            data = summary['data']
            
            # Separate negative and positive
            negative_entries = data[data.get('HasNegativeComments', pd.Series([False]*len(data))) == True]
            positive_entries = data[data.get('HasNegativeComments', pd.Series([False]*len(data))) == False]
            
            # Show negative entries first (most important)
            if len(negative_entries) > 0:
                f.write("### Students with Negative Comments Across Multiple Sections\n\n")
                
                for idx, row in negative_entries.iterrows():
                    identifier = row.iloc[0]  # First column is the identifier
                    sections = row['CourseSectionNumber']
                    response_count = row.get('ResponseCount', len(sections))
                    
                    f.write(f"#### Identifier: `{identifier}`\n\n")
                    f.write(f"- **Appears in:** {len(sections)} section(s): {', '.join(map(str, sections))}\n")
                    f.write(f"- **Total responses:** {response_count}\n")
                    f.write(f"- **Status:** **HAS NEGATIVE COMMENTS**\n\n")
                    
                    # Show negative comments with better formatting
                    if 'Q2' in row and row['Q2']:
                        comments = [c for c in row['Q2'] if c and str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none']]
                        negative_comments = [c for c in comments if any(word in str(c).lower() for word in ['not', 'disappoint', 'poor', 'bad', 'worst', 'terrible', 'unprepared', 'distracted', 'disjointed', 'nuisance', 'could be better', 'needs improvement', 'should not', 'waste'])]
                        if negative_comments:
                            f.write("**Instructor Comments (Q2):**\n\n")
                            for i, comment in enumerate(negative_comments[:3], 1):  # Show first 3
                                comment_clean = str(comment).strip()
                                if len(comment_clean) > 500:
                                    comment_clean = comment_clean[:497] + "..."
                                f.write(f"> {comment_clean}\n\n")
                    
                    if 'Q8' in row and row['Q8']:
                        comments = [c for c in row['Q8'] if c and str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none']]
                        negative_comments = [c for c in comments if any(word in str(c).lower() for word in ['not', 'less helpful', 'could be improved', 'needs improvement', 'too long', 'too short', 'boring', 'unclear', 'waste', 'not helpful'])]
                        if negative_comments:
                            f.write("**Course Comments (Q8):**\n\n")
                            for i, comment in enumerate(negative_comments[:3], 1):  # Show first 3
                                comment_clean = str(comment).strip()
                                if len(comment_clean) > 500:
                                    comment_clean = comment_clean[:497] + "..."
                                f.write(f"> {comment_clean}\n\n")
                    
                    if 'Q16' in row and row['Q16']:
                        comments = [c for c in row['Q16'] if c and str(c).strip() and str(c).lower() not in ['na', 'n/a', 'none']]
                        negative_comments = [c for c in comments if any(word in str(c).lower() for word in ['not', 'disappoint', 'poor', 'bad', 'worst', 'terrible', 'could be better', 'needs improvement', 'should not'])]
                        if negative_comments:
                            f.write("**Additional Feedback (Q16):**\n\n")
                            for i, comment in enumerate(negative_comments[:3], 1):  # Show first 3
                                comment_clean = str(comment).strip()
                                if len(comment_clean) > 500:
                                    comment_clean = comment_clean[:497] + "..."
                                f.write(f"> {comment_clean}\n\n")
                    
                    f.write("---\n\n")
            
            # Show positive entries (briefly)
            if len(positive_entries) > 0:
                f.write("### Students in Multiple Sections (No Negative Comments)\n\n")
                
                for idx, row in positive_entries.iterrows():
                    identifier = row.iloc[0]
                    sections = row['CourseSectionNumber']
                    response_count = row.get('ResponseCount', len(sections))
                    f.write(f"- **{identifier}:** {len(sections)} section(s) ({', '.join(map(str, sections))}) - {response_count} response(s)\n")
                
                f.write("\n---\n\n")
        
        # Add a section for all negative comments by section
        f.write("## Negative Comments by Section\n\n")
        
        negative_responses = df[
            (df.get('Has_Negative_Comment_Q2', pd.Series([False]*len(df))) == True) |
            (df.get('Has_Negative_Comment_Q8', pd.Series([False]*len(df))) == True) |
            (df.get('Has_Negative_Comment_Q16', pd.Series([False]*len(df))) == True)
        ]
        
        if len(negative_responses) > 0:
            # Group by section for better organization
            for section in sorted(negative_responses['CourseSectionNumber'].dropna().unique()):
                section_responses = negative_responses[negative_responses['CourseSectionNumber'] == section]
                f.write(f"### Section: `{section}` ({len(section_responses)} negative response(s))\n\n")
                
                for idx, row in section_responses.iterrows():
                    identifiers = []
                    if pd.notna(row.get('RecipientEmail')):
                        identifiers.append(f"**Email:** `{row['RecipientEmail']}`")
                    if pd.notna(row.get('ResponseId')):
                        identifiers.append(f"**ID:** `{row['ResponseId']}`")
                    if pd.notna(row.get('IPAddress')):
                        identifiers.append(f"**IP:** `{row['IPAddress']}`")
                    
                    f.write(f"**Student:** {' | '.join(identifiers) if identifiers else 'No identifiers'}\n\n")
                    
                    if pd.notna(row.get('Q2')) and row.get('Has_Negative_Comment_Q2', False):
                        comment = str(row['Q2']).strip()
                        if len(comment) > 500:
                            comment = comment[:497] + "..."
                        f.write(f"**Instructor Comment (Q2):**\n\n")
                        f.write(f"> {comment}\n\n")
                    
                    if pd.notna(row.get('Q8')) and row.get('Has_Negative_Comment_Q8', False):
                        comment = str(row['Q8']).strip()
                        if len(comment) > 500:
                            comment = comment[:497] + "..."
                        f.write(f"**Course Comment (Q8):**\n\n")
                        f.write(f"> {comment}\n\n")
                    
                    if pd.notna(row.get('Q16')) and row.get('Has_Negative_Comment_Q16', False):
                        comment = str(row['Q16']).strip()
                        if len(comment) > 500:
                            comment = comment[:497] + "..."
                        f.write(f"**Additional Feedback (Q16):**\n\n")
                        f.write(f"> {comment}\n\n")
                    
                    f.write("---\n\n")
        else:
            f.write("No negative comments found.\n\n")
        
        f.write("\n---\n\n")
        f.write("*End of Report*\n")
    
    print(f"✅ Summary report generated: {output_file}")
    
    # Also create a simplified CSV for easy filtering
    csv_output = csv_file.replace('.csv', '_CrossReference_Summary.csv')
    
    # Create a simplified cross-reference table
    cross_ref_rows = []
    
    for summary in summaries:
        data = summary['data']
        identifier_col = data.columns[0]
        
        for idx, row in data.iterrows():
            identifier = row[identifier_col]
            sections = row['CourseSectionNumber']
            has_negative = row.get('HasNegativeComments', False)
            
            for section in sections:
                cross_ref_rows.append({
                    'Identifier_Type': identifier_col,
                    'Identifier': identifier,
                    'Section': section,
                    'Has_Negative_Comments': has_negative,
                    'Total_Sections': len(sections),
                    'Total_Responses': row.get('ResponseCount', len(sections))
                })
    
    if cross_ref_rows:
        cross_ref_df = pd.DataFrame(cross_ref_rows)
        cross_ref_df = cross_ref_df.sort_values(['Has_Negative_Comments', 'Total_Sections'], ascending=[False, False])
        cross_ref_df.to_csv(csv_output, index=False)
        print(f"✅ Cross-reference CSV generated: {csv_output}")
    
    return output_file, csv_output

def main():
    """Main function"""
    import sys
    
    print("🎯 Cross-Reference Summary Report Generator")
    print("=" * 60)
    
    # Get CSV file from command line or use default
    csv_file = None
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
    
    report_file, csv_file = generate_summary_report(csv_file)
    
    if report_file:
        print(f"\n✅ Summary complete!")
        print(f"📄 Markdown report: {report_file}")
        if csv_file:
            print(f"📊 Simplified CSV: {csv_file}")
        print(f"\n💡 Open the .md file to preview with formatted Markdown")
        print(f"   Or use the CSV file to filter and sort in Excel/Google Sheets")

if __name__ == "__main__":
    main()

