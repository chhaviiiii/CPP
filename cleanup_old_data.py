#!/usr/bin/env python3
"""
Clean up old data files from the data directory
Removes:
- Test files (containing "D1 test" in filename)
- Older versions of files when newer versions exist
"""

import os
from pathlib import Path
from datetime import datetime

def cleanup_old_data_files(data_dir='data', dry_run=True):
    """
    Clean up old data files
    
    Args:
        data_dir: Directory containing data files
        dry_run: If True, only show what would be deleted without actually deleting
    """
    data_path = Path(data_dir)
    
    if not data_path.exists():
        print(f"❌ Error: Directory '{data_dir}' does not exist")
        return
    
    files_to_delete = []
    reasons = {}
    
    # Get all CSV files
    csv_files = list(data_path.glob('*.csv'))
    
    # 1. Identify test files (containing "D1 test")
    for f in csv_files:
        if 'D1 test' in f.name:
            files_to_delete.append(f)
            reasons[f.name] = "Test file (contains 'D1 test')"
    
    # 2. Identify older versions of files
    # Group files by base name (without date)
    file_groups = {}
    for f in csv_files:
        # Extract base name (remove date patterns)
        base_name = f.name
        # Remove date patterns like "November 20, 2025" or "September 11, 2025"
        import re
        base_name_clean = re.sub(r'_\d{4}-\d{2}-\d{2}_\d{2}\.\d{2}', '', base_name)
        base_name_clean = re.sub(r'_\w+ \d+, \d{4}_\d{2}\.\d{2}', '', base_name_clean)
        
        # For CompSci Template files, check if there are multiple versions
        if 'CompSci Template' in base_name:
            if 'CompSci Template' not in file_groups:
                file_groups['CompSci Template'] = []
            file_groups['CompSci Template'].append(f)
    
    # For each group, keep the newest and mark older ones for deletion
    for group_name, files in file_groups.items():
        if len(files) > 1:
            # Sort by modification time (newest first)
            files_sorted = sorted(files, key=lambda x: x.stat().st_mtime, reverse=True)
            newest = files_sorted[0]
            
            # Mark older files for deletion
            for old_file in files_sorted[1:]:
                if old_file not in files_to_delete:
                    files_to_delete.append(old_file)
                    reasons[old_file.name] = f"Older version (newer version: {newest.name})"
    
    # Display what will be deleted
    if not files_to_delete:
        print("✅ No old files to clean up!")
        return
    
    print(f"\n📋 Files to {'delete' if not dry_run else 'delete (DRY RUN)'}:")
    print("=" * 80)
    total_size = 0
    for f in sorted(files_to_delete, key=lambda x: x.stat().st_mtime):
        size = f.stat().st_size
        total_size += size
        mtime = datetime.fromtimestamp(f.stat().st_mtime)
        reason = reasons.get(f.name, "Unknown reason")
        print(f"  {mtime.strftime('%Y-%m-%d %H:%M')}  {size/1024:7.1f}KB  {f.name}")
        print(f"    Reason: {reason}")
    
    print("=" * 80)
    print(f"Total: {len(files_to_delete)} files, {total_size/1024/1024:.2f} MB")
    
    if dry_run:
        print("\n⚠️  DRY RUN MODE - No files were actually deleted")
        print("Run with dry_run=False to actually delete these files")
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
    
    cleanup_old_data_files(data_dir='data', dry_run=dry_run)

