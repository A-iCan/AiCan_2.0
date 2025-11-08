#!/usr/bin/env python3
"""
Google Drive Archive Script
Archives large files/directories to Google Drive and cleans up local copies.

Usage:
    python3 scripts/archive_to_gdrive.py --source bus --target "DevAge Archive/bus"
    python3 scripts/archive_to_gdrive.py --source projects --target "DevAge Archive/projects"
"""

import os
import sys
import json
import argparse
import subprocess
import tarfile
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional

# Try to import Google Drive libraries
try:
    from pydrive2.auth import GoogleAuth
    from pydrive2.drive import GoogleDrive
    PYDRIVE_AVAILABLE = True
except ImportError:
    PYDRIVE_AVAILABLE = False
    print("⚠️  pydrive2 not installed. Install with: pip install PyDrive2")


def check_rclone() -> bool:
    """Check if rclone is available."""
    try:
        result = subprocess.run(['rclone', 'version'], capture_output=True, timeout=5)
        return result.returncode == 0
    except:
        return False


def archive_to_tar(source_path: str, output_path: str) -> bool:
    """Create a compressed tar archive of the source directory."""
    try:
        source = Path(source_path)
        if not source.exists():
            print(f"❌ Source path does not exist: {source_path}")
            return False
        
        print(f"📦 Creating archive: {output_path}")
        
        with tarfile.open(output_path, 'w:gz') as tar:
            tar.add(source_path, arcname=source.name)
        
        archive_size = os.path.getsize(output_path) / (1024 * 1024)  # MB
        print(f"✅ Archive created: {output_path} ({archive_size:.2f} MB)")
        return True
    except Exception as e:
        print(f"❌ Archive creation failed: {e}")
        return False


def upload_with_rclone(local_path: str, remote_path: str, remote_name: str = "gdrive") -> bool:
    """Upload file to Google Drive using rclone."""
    try:
        print(f"☁️  Uploading to Google Drive: {remote_path}")
        cmd = ['rclone', 'copy', local_path, f"{remote_name}:{remote_path}", '--progress']
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=3600)
        
        if result.returncode == 0:
            print(f"✅ Upload complete: {remote_path}")
            return True
        else:
            print(f"❌ Upload failed: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Upload error: {e}")
        return False


def upload_with_pydrive(local_path: str, remote_folder_name: str) -> bool:
    """Upload file to Google Drive using PyDrive2."""
    if not PYDRIVE_AVAILABLE:
        print("❌ PyDrive2 not available")
        return False
    
    try:
        # Authenticate
        gauth = GoogleAuth()
        gauth.LoadCredentialsFile("credentials.json")
        
        if gauth.credentials is None:
            gauth.LocalWebserverAuth()
        elif gauth.access_token_expired:
            gauth.Refresh()
        else:
            gauth.Authorize()
        
        gauth.SaveCredentialsFile("credentials.json")
        drive = GoogleDrive(gauth)
        
        # Find or create folder
        folder_id = None
        file_list = drive.ListFile({'q': f"title='{remote_folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"}).GetList()
        
        if file_list:
            folder_id = file_list[0]['id']
        else:
            folder_metadata = {
                'title': remote_folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            folder = drive.CreateFile(folder_metadata)
            folder.Upload()
            folder_id = folder['id']
        
        # Upload file
        file_metadata = {
            'title': os.path.basename(local_path),
            'parents': [{'id': folder_id}]
        }
        file = drive.CreateFile(file_metadata)
        file.SetContentFile(local_path)
        file.Upload()
        
        print(f"✅ Upload complete: {os.path.basename(local_path)}")
        return True
    except Exception as e:
        print(f"❌ Upload error: {e}")
        return False


def cleanup_local(source_path: str, archive_path: str, keep_archive: bool = False) -> bool:
    """Remove local source after successful upload."""
    try:
        source = Path(source_path)
        
        if source.is_file():
            print(f"🗑️  Removing file: {source_path}")
            source.unlink()
        elif source.is_dir():
            print(f"🗑️  Removing directory: {source_path}")
            shutil.rmtree(source_path)
        
        if not keep_archive and os.path.exists(archive_path):
            print(f"🗑️  Removing archive: {archive_path}")
            os.remove(archive_path)
        
        print("✅ Cleanup complete")
        return True
    except Exception as e:
        print(f"❌ Cleanup failed: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Archive files to Google Drive')
    parser.add_argument('--source', required=True, help='Source directory or file to archive')
    parser.add_argument('--target', required=True, help='Target path in Google Drive')
    parser.add_argument('--keep-local', action='store_true', help='Keep local copy after upload')
    parser.add_argument('--keep-archive', action='store_true', help='Keep archive file after upload')
    parser.add_argument('--method', choices=['rclone', 'pydrive', 'auto'], default='auto', help='Upload method')
    
    args = parser.parse_args()
    
    source_path = os.path.abspath(args.source)
    target_path = args.target
    
    if not os.path.exists(source_path):
        print(f"❌ Source path does not exist: {source_path}")
        sys.exit(1)
    
    # Create archive
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_name = f"{os.path.basename(source_path)}_{timestamp}.tar.gz"
    archive_path = os.path.join("/tmp", archive_name)
    
    if not archive_to_tar(source_path, archive_path):
        sys.exit(1)
    
    # Determine upload method
    upload_method = args.method
    if upload_method == 'auto':
        if check_rclone():
            upload_method = 'rclone'
        elif PYDRIVE_AVAILABLE:
            upload_method = 'pydrive'
        else:
            print("❌ No Google Drive upload method available")
            print("   Install rclone: brew install rclone")
            print("   Or install PyDrive2: pip install PyDrive2")
            sys.exit(1)
    
    # Upload
    success = False
    if upload_method == 'rclone':
        success = upload_with_rclone(archive_path, target_path)
    elif upload_method == 'pydrive':
        folder_name = os.path.dirname(target_path) or "DevAge Archive"
        success = upload_with_pydrive(archive_path, folder_name)
    
    if not success:
        print("❌ Upload failed. Keeping local files.")
        sys.exit(1)
    
    # Cleanup
    if not args.keep_local:
        cleanup_local(source_path, archive_path, args.keep_archive)
    
    print("✅ Archive and upload complete!")


if __name__ == "__main__":
    main()

