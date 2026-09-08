#!/usr/bin/env python3
"""
Clean up PDF reports - keep only instructor-based reports from November 20, 2025
"""

import os
from pathlib import Path
from datetime import datetime

def cleanup_pdf_reports(reports_dir='analysis_pdf_reports', dry_run=True, keep_only_november=True):
    """
    Clean up PDF reports
    
    Args:
        reports_dir: Directory containing PDF reports
        dry_run: If True, only show what would be deleted without actually deleting
        keep_only_november: If True, only keep November 20, 2025 reports
    """
    reports_path = Path(reports_dir)
    
    if not reports_path.exists():
        print(f"❌ Error: Directory '{reports_dir}' does not exist")
        return
    
    all_files = list(reports_path.glob('*.pdf'))
    
    # Instructor names
    instructors = ['Analise_Hofmann', 'Ela_Bhandari', 'Marianita_Paspuel', 
                   'Matthew_Connell', 'Siliang_Liu', 'Socorro_Dominquez_Vidana']
    
    files_to_keep = []
    files_to_delete = []
    
    for f in all_files:
        is_instructor_file = any(instructor in f.name for instructor in instructors)
        
        if is_instructor_file:
            if keep_only_november:
                # Check if file is from November 20, 2025
                mtime = datetime.fromtimestamp(f.stat().st_mtime)
                if mtime.year == 2025 and mtime.month == 11 and mtime.day == 20:
                    files_to_keep.append(f)
                else:
                    files_to_delete.append(f)
            else:
                files_to_keep.append(f)
        else:
            files_to_delete.append(f)
    
    # Display what will be kept
    print(f"\n📋 Files to KEEP ({len(files_to_keep)}):")
    print("=" * 80)
    for f in sorted(files_to_keep):
        mtime = datetime.fromtimestamp(f.stat().st_mtime)
        size = f.stat().st_size / 1024
        print(f"  {mtime.strftime('%Y-%m-%d %H:%M')}  {size:6.1f}KB  {f.name}")
    
    # Display what will be deleted
    if not files_to_delete:
        print("\n✅ No files to delete!")
        return
    
    print(f"\n📋 Files to {'delete' if not dry_run else 'delete (DRY RUN)'} ({len(files_to_delete)}):")
    print("=" * 80)
    total_size = 0
    for f in sorted(files_to_delete):
        size = f.stat().st_size
        total_size += size
        mtime = datetime.fromtimestamp(f.stat().st_mtime)
        is_instructor = any(instructor in f.name for instructor in instructors)
        reason = "Old instructor report" if is_instructor else "Non-instructor report"
        print(f"  {mtime.strftime('%Y-%m-%d %H:%M')}  {size/1024:7.1f}KB  {f.name}")
        print(f"    Reason: {reason}")
    
    print("=" * 80)
    print(f"Total: {len(files_to_delete)} files, {total_size/1024/1024:.2f} MB")
    
    if dry_run:
        print("\n⚠️  DRY RUN MODE - No files were actually deleted")
        print("Run with --execute to actually delete these files")
    else:
        # Actually delete the files
        print("\n🗑️  Deleting files...")
        deleted_count = 0
        for f in files_to_delete:
            try:
                f.unlink()
                deleted_count += 1
                print(f"  ✅ Deleted: {f.name}")
            except Exception as e:
                print(f"  ❌ Error deleting {f.name}: {e}")
        
        print(f"\n✅ Successfully deleted {deleted_count} out of {len(files_to_delete)} files")
        print(f"✅ Kept {len(files_to_keep)} instructor reports from November 20, 2025")

if __name__ == "__main__":
    import sys
    
    # Check for --execute flag
    dry_run = '--execute' not in sys.argv
    
    if dry_run:
        print("🔍 DRY RUN MODE - Showing what would be deleted")
        print("Add --execute flag to actually delete files\n")
    else:
        print("⚠️  EXECUTE MODE - Files will be permanently deleted\n")
        response = input("Are you sure you want to proceed? (yes/no): ")
        if response.lower() != 'yes':
            print("Cancelled.")
            sys.exit(0)
    
    cleanup_pdf_reports(reports_dir='analysis_pdf_reports', dry_run=dry_run, keep_only_november=True)

