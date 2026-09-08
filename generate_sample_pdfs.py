#!/usr/bin/env python3
"""
Generate sample PDFs for both analysis types
"""

import os
import shutil
from survey_analyzer import SurveyAnalysisPDFSystem
from comprehensive_course_section_analysis import ComprehensiveCourseSectionAnalysis

def main():
    print("=" * 80)
    print("Generating Sample PDFs for Both Analysis Types")
    print("=" * 80)
    
    # Use the CompSci Template CSV file
    csv_file = "data/CompSci Template Feb 21 2025_December 4, 2025_14.20.csv"
    
    if not os.path.exists(csv_file):
        print(f"❌ Error: CSV file not found: {csv_file}")
        return
    
    # Create sample output directories
    sample_output_dir = "sample_pdfs"
    os.makedirs(sample_output_dir, exist_ok=True)
    
    # ==========================================
    # 1. CompSci Template (By Instructor)
    # ==========================================
    print("\n" + "=" * 80)
    print("1. Generating CompSci Template (By Instructor) Sample PDFs")
    print("=" * 80)
    
    try:
        separation_method = 'facilitator'
        analyzer = SurveyAnalysisPDFSystem(csv_file, separation_method)
        generated_files = analyzer.generate_all_pdf_reports()
        
        # Copy first few PDFs to sample directory
        source_folder = 'analysis_pdf_reports'
        if os.path.exists(source_folder):
            pdf_files = [f for f in os.listdir(source_folder) if f.endswith('.pdf')]
            sample_count = min(3, len(pdf_files))  # Get up to 3 sample PDFs
            
            compsci_dir = os.path.join(sample_output_dir, "compsci_template_by_instructor")
            os.makedirs(compsci_dir, exist_ok=True)
            
            for i, pdf_file in enumerate(pdf_files[:sample_count]):
                source_path = os.path.join(source_folder, pdf_file)
                dest_path = os.path.join(compsci_dir, pdf_file)
                shutil.copy2(source_path, dest_path)
                print(f"✅ Copied sample PDF: {pdf_file}")
            
            print(f"\n✅ Generated {len(pdf_files)} CompSci Template PDFs")
            print(f"📁 Sample PDFs saved in: {compsci_dir}/")
    except Exception as e:
        print(f"❌ Error generating CompSci Template PDFs: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # ==========================================
    # 2. Comprehensive Section Analysis
    # ==========================================
    print("\n" + "=" * 80)
    print("2. Generating Comprehensive Section Analysis Sample PDFs")
    print("=" * 80)
    
    try:
        analyzer = ComprehensiveCourseSectionAnalysis([csv_file], filter_sections=None)
        generated_files = analyzer.generate_all_section_reports()
        
        # Copy first few PDFs to sample directory
        source_folder = 'course_section_analysis_reports'
        if os.path.exists(source_folder):
            comprehensive_dir = os.path.join(sample_output_dir, "comprehensive_section_analysis")
            os.makedirs(comprehensive_dir, exist_ok=True)
            
            pdf_count = 0
            sample_count = 3  # Get up to 3 sample PDFs
            
            # Walk through subdirectories to find PDFs
            for root, dirs, files in os.walk(source_folder):
                for pdf_file in files:
                    if pdf_file.endswith('.pdf') and pdf_count < sample_count:
                        source_path = os.path.join(root, pdf_file)
                        # Preserve directory structure in sample folder
                        rel_path = os.path.relpath(root, source_folder)
                        if rel_path == '.':
                            dest_path = os.path.join(comprehensive_dir, pdf_file)
                        else:
                            dest_subdir = os.path.join(comprehensive_dir, rel_path)
                            os.makedirs(dest_subdir, exist_ok=True)
                            dest_path = os.path.join(dest_subdir, pdf_file)
                        
                        shutil.copy2(source_path, dest_path)
                        print(f"✅ Copied sample PDF: {rel_path}/{pdf_file}")
                        pdf_count += 1
                
                if pdf_count >= sample_count:
                    break
            
            print(f"\n✅ Generated {len(generated_files)} Comprehensive Section Analysis PDFs")
            print(f"📁 Sample PDFs saved in: {comprehensive_dir}/")
    except Exception as e:
        print(f"❌ Error generating Comprehensive Section Analysis PDFs: {str(e)}")
        import traceback
        traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("✅ Sample PDF Generation Complete!")
    print("=" * 80)
    print(f"\n📁 All sample PDFs are in: {sample_output_dir}/")
    print("   - compsci_template_by_instructor/ : CompSci Template (By Instructor) samples")
    print("   - comprehensive_section_analysis/ : Comprehensive Section Analysis samples")

if __name__ == "__main__":
    main()







