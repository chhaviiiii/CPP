#!/usr/bin/env python3
"""
Separate CSV data by Instructor and CourseSectionNumber
Creates separate CSV files for each unique combination
"""

import pandas as pd
import os
import sys
from pathlib import Path

def find_data_start_row(df):
    """Find the first row that contains actual survey data"""
    for i in range(min(25, len(df))):
        row = df.iloc[i]
        # Check if this row looks like data (has ResponseId that starts with R_)
        response_id = str(row.get('ResponseId', ''))
        if response_id.startswith('R_'):
            return i
        # Also check if it's a date in StartDate column
        start_date = str(row.get('StartDate', ''))
        if start_date and len(start_date) > 10 and start_date[:4].isdigit():
            return i
    return 0

def clean_column_names(df):
    """Clean column names by removing JSON-like prefixes"""
    df.columns = [col.split('"')[0] if '"' in col else col for col in df.columns]
    return df

def separate_by_instructor_section(csv_file_path, output_dir=None):
    """
    Separate CSV data by Instructor and CourseSectionNumber
    
    Args:
        csv_file_path: Path to the input CSV file
        output_dir: Directory to save separated files (default: same directory as input)
    """
    print("🔄 Loading CSV file...")
    
    # Read the CSV file
    df = pd.read_csv(csv_file_path)
    
    # Clean column names
    df = clean_column_names(df)
    
    # Find data start row
    data_start_row = find_data_start_row(df)
    if data_start_row > 0:
        print(f"📋 Removing {data_start_row} metadata rows...")
        df = df.iloc[data_start_row:].reset_index(drop=True)
    
    # Check if first row is still a header row (contains "Start Date" or similar)
    if len(df) > 0:
        first_val = str(df.iloc[0].get('StartDate', ''))
        if 'Start Date' in first_val or not (first_val[:4].isdigit() if len(first_val) >= 4 else False):
            # This is a header row, skip it
            df = df.iloc[1:].reset_index(drop=True)
            print("📋 Removed additional header row")
    
    # Standardize column names - handle both Q1 and Instructor columns
    # Use Q1 as Instructor if Instructor column doesn't exist or is empty
    if 'Q1' in df.columns:
        if 'Instructor' not in df.columns:
            df['Instructor'] = df['Q1']
        else:
            # Fill missing Instructor values with Q1
            df['Instructor'] = df['Instructor'].fillna(df['Q1'])
    
    # Check required columns
    required_cols = ['Instructor', 'CourseSectionNumber']
    missing_cols = [col for col in required_cols if col not in df.columns]
    
    if missing_cols:
        print(f"❌ Error: Missing required columns: {missing_cols}")
        print(f"Available columns: {list(df.columns)}")
        return
    
    # Filter out rows with missing Instructor or CourseSectionNumber
    # Also filter out rows where Instructor or CourseSectionNumber are empty strings or contain JSON/metadata
    initial_count = len(df)
    
    # Clean the data - remove rows where Instructor or CourseSectionNumber are invalid
    mask = (
        df['Instructor'].notna() & 
        (df['Instructor'].astype(str).str.strip() != '') &
        ~df['Instructor'].astype(str).str.contains('ImportId', na=False) &
        ~df['Instructor'].astype(str).str.contains('course facilitator', na=False, case=False) &
        df['CourseSectionNumber'].notna() &
        (df['CourseSectionNumber'].astype(str).str.strip() != '') &
        ~df['CourseSectionNumber'].astype(str).str.contains('ImportId', na=False) &
        ~df['CourseSectionNumber'].astype(str).str.contains('CourseSectionNumber', na=False)
    )
    
    df = df[mask].copy()
    filtered_count = len(df)
    
    if initial_count != filtered_count:
        print(f"📊 Filtered out {initial_count - filtered_count} rows with missing/invalid Instructor or CourseSectionNumber")
    
    # Get unique combinations
    combinations = df.groupby(['Instructor', 'CourseSectionNumber']).size().reset_index(name='Count')
    
    print(f"\n📊 Found {len(combinations)} unique Instructor/Section combinations:")
    print("-" * 80)
    for idx, row in combinations.iterrows():
        print(f"  {idx + 1}. {row['Instructor']} - Section {row['CourseSectionNumber']} ({row['Count']} responses)")
    
    # Set up output directory
    if output_dir is None:
        csv_path = Path(csv_file_path)
        output_dir = csv_path.parent / f"{csv_path.stem}_separated"
    else:
        output_dir = Path(output_dir)
    
    output_dir.mkdir(exist_ok=True)
    print(f"\n📁 Output directory: {output_dir}")
    
    # Create separate files for each combination
    print("\n🔄 Creating separate CSV files...")
    created_files = []
    
    for idx, combo in combinations.iterrows():
        instructor = str(combo['Instructor']).strip()
        section = str(combo['CourseSectionNumber']).strip()
        
        # Filter data for this combination
        filtered_df = df[
            (df['Instructor'] == combo['Instructor']) & 
            (df['CourseSectionNumber'] == combo['CourseSectionNumber'])
        ].copy()
        
        # Create safe filename
        safe_instructor = "".join(c for c in instructor if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_section = "".join(c for c in section if c.isalnum() or c in (' ', '-', '_')).strip()
        filename = f"{safe_instructor}_{safe_section}.csv"
        filepath = output_dir / filename
        
        # Save to CSV
        filtered_df.to_csv(filepath, index=False)
        created_files.append(filepath)
        print(f"  ✅ Created: {filename} ({len(filtered_df)} rows)")
    
    print(f"\n✅ Successfully created {len(created_files)} separate CSV files in:")
    print(f"   {output_dir}")
    
    return output_dir, created_files

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage: python separate_by_instructor_section.py <csv_file_path> [output_dir]")
        print("\nExample:")
        print("  python separate_by_instructor_section.py data/survey.csv")
        print("  python separate_by_instructor_section.py data/survey.csv output/")
        sys.exit(1)
    
    csv_file = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    
    if not os.path.exists(csv_file):
        print(f"❌ Error: File not found: {csv_file}")
        sys.exit(1)
    
    try:
        separate_by_instructor_section(csv_file, output_dir)
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()

