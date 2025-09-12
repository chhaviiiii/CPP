#!/usr/bin/env python3
"""
Simple Interface for Survey Analysis System - PDF Version
Just run this script with your CSV file path to generate all PDF reports
"""

import sys
import os
from survey_analyzer import SurveyAnalysisPDFSystem

def main():
    """Simple interface to run the PDF analysis system"""
    print("🎯 Survey Analysis System - PDF Version")
    print("=" * 50)
    
    # Check if CSV file path is provided as argument
    if len(sys.argv) > 1:
        csv_file = sys.argv[1]
    else:
        # Default file path
        csv_file = "/Users/chhavinayyar/CPP/data/CompSci Template Feb 21 2025_September 11, 2025_17.09.csv"
        print(f"📁 Using default file: {csv_file}")
    
    # Check if file exists
    if not os.path.exists(csv_file):
        print(f"❌ Error: File not found: {csv_file}")
        print("Usage: python3 run_pdf_analysis.py [path_to_csv_file]")
        return
    
    print(f"📊 Analyzing survey data from: {os.path.basename(csv_file)}")
    print("📄 Generating professional PDF reports...")
    print()
    
    try:
        # Initialize and run the PDF system
        system = SurveyAnalysisPDFSystem(csv_file)
        generated_files = system.generate_all_pdf_reports()
        summary_file = system.generate_summary_pdf()
        
        print(f"\n🎉 PDF Analysis Complete!")
        print(f"📊 Generated {len(generated_files)} individual facilitator PDF reports")
        print(f"📋 Generated 1 overall summary PDF report")
        print(f"📁 All PDF files saved in: {system.output_dir}/")
        print()
        print("📄 Generated PDF Reports:")
        for file in generated_files:
            print(f"   • {os.path.basename(file)}")
        print(f"   • {os.path.basename(summary_file)}")
        print()
        print("💡 You can now open these PDF files in any PDF viewer!")
        
    except Exception as e:
        print(f"❌ Error during PDF generation: {str(e)}")
        print("Please check your CSV file format and try again.")

if __name__ == "__main__":
    main()
