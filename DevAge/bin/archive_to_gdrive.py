#!/usr/bin/env python3
"""
Google Drive Archival Script
Automated daily backup of Scientific Notebook and related logs to Google Drive

Requires:
- google-auth-oauthlib
- google-auth-httplib2
- google-api-python-client

Install: pip3 install google-auth-oauthlib google-auth-httplib2 google-api-python-client
"""

import io
import json
import logging
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from typing import List, Optional

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials as OAuthCredentials
    from google.oauth2.service_account import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload, MediaIoBaseUpload

    GOOGLE_LIBS_AVAILABLE = True
except ImportError:
    GOOGLE_LIBS_AVAILABLE = False

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - [GDRIVE_ARCHIVAL] - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Paths
CONFIG_FILE = Path("/Users/nguythe/DevAge/config/gdrive/gdrive_config.json")
TOKENS_DIR = Path("/Users/nguythe/DevAge/config/gdrive/tokens")
SCIENTIFIC_NOTEBOOK = Path("/Users/nguythe/DevAge/scientific_notebook.db")
BUS_MESSAGES = Path("/Users/nguythe/DevAge/bus/message_bus.jsonl")
LOG_DIR = Path("/Users/nguythe/DevAge/logs")


class GDriveArchiver:
    """Google Drive archival handler"""

    SCOPES = ["https://www.googleapis.com/auth/drive.file"]

    def __init__(self):
        """Initialize archiver"""
        self.config = self._load_config()
        self.service = None
        self.tokens_dir = TOKENS_DIR
        self.tokens_dir.mkdir(parents=True, exist_ok=True)

    def _load_config(self) -> dict:
        """Load configuration"""
        try:
            if CONFIG_FILE.exists():
                with open(CONFIG_FILE, "r") as f:
                    return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load config: {e}")
        return {"gdrive_enabled": False}

    def authenticate(self) -> bool:
        """Authenticate with Google Drive"""
        if not GOOGLE_LIBS_AVAILABLE:
            logger.error("Google libraries not installed. Install with:")
            logger.error(
                "  pip3 install google-auth-oauthlib google-auth-httplib2 google-api-python-client"
            )
            return False

        try:
            creds = None
            token_file = self.tokens_dir / "token.json"

            # Load existing token
            if token_file.exists():
                creds = OAuthCredentials.from_authorized_user_file(str(token_file), self.SCOPES)

            # If no valid credentials, get new ones
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    # Note: requires credentials.json from Google Cloud Console
                    credentials_file = self.tokens_dir / "credentials.json"
                    if not credentials_file.exists():
                        logger.error("credentials.json not found. Set up OAuth via:")
                        logger.error("  1. Go to https://console.cloud.google.com")
                        logger.error("  2. Create OAuth 2.0 Desktop Application")
                        logger.error("  3. Download credentials.json to config/gdrive/")
                        return False

                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(credentials_file), self.SCOPES
                    )
                    creds = flow.run_local_server(port=0)

                # Save token for future use
                with open(token_file, "w") as f:
                    f.write(creds.to_json())

            self.service = build("drive", "v3", credentials=creds)
            logger.info("✅ Authenticated with Google Drive")
            return True

        except Exception as e:
            logger.error(f"Authentication failed: {e}")
            return False

    def create_archive(self, archive_name: str) -> Optional[bytes]:
        """Create ZIP archive of Scientific Notebook and related files"""
        try:
            logger.info(f"Creating archive: {archive_name}")

            archive_buffer = io.BytesIO()
            with zipfile.ZipFile(archive_buffer, "w", zipfile.ZIP_DEFLATED) as zipf:

                # Add Scientific Notebook
                if SCIENTIFIC_NOTEBOOK.exists():
                    zipf.write(SCIENTIFIC_NOTEBOOK, arcname="scientific_notebook.db")
                    logger.info(
                        f"  ✓ Added scientific_notebook.db ({SCIENTIFIC_NOTEBOOK.stat().st_size / 1024 / 1024:.1f}MB)"
                    )

                # Add bus messages
                if BUS_MESSAGES.exists():
                    zipf.write(BUS_MESSAGES, arcname="message_bus.jsonl")
                    logger.info(
                        f"  ✓ Added message_bus.jsonl ({BUS_MESSAGES.stat().st_size / 1024 / 1024:.1f}MB)"
                    )

                # Add activity logs
                if LOG_DIR.exists():
                    for log_file in LOG_DIR.glob("*.log"):
                        zipf.write(log_file, arcname=f"logs/{log_file.name}")
                    logger.info(f"  ✓ Added activity logs")

            archive_buffer.seek(0)
            logger.info(
                f"Archive created: {archive_name} ({len(archive_buffer.getvalue()) / 1024 / 1024:.1f}MB)"
            )
            return archive_buffer.getvalue()

        except Exception as e:
            logger.error(f"Failed to create archive: {e}")
            return None

    def upload_to_gdrive(
        self, archive_data: bytes, archive_name: str, folder_id: Optional[str] = None
    ) -> bool:
        """Upload archive to Google Drive"""
        try:
            if not self.service:
                logger.error("Not authenticated with Google Drive")
                return False

            folder_id = folder_id or self.config.get("folder_id")
            if not folder_id:
                logger.error("Google Drive folder ID not configured")
                return False

            # Create file metadata
            file_metadata = {
                "name": archive_name,
                "parents": [folder_id],
                "description": f"Scientific Notebook backup - {datetime.now().isoformat()}",
            }

            # Upload
            media = MediaIoBaseUpload(
                io.BytesIO(archive_data), mimetype="application/zip", resumable=True
            )
            file = (
                self.service.files()
                .create(body=file_metadata, media_body=media, fields="id, webViewLink")
                .execute()
            )

            logger.info(f"✅ Uploaded to Google Drive")
            logger.info(f"   File ID: {file.get('id')}")
            logger.info(f"   Link: {file.get('webViewLink')}")
            return True

        except Exception as e:
            logger.error(f"Upload to Google Drive failed: {e}")
            return False

    def cleanup_old_backups(self, folder_id: Optional[str] = None, days: int = 90) -> int:
        """Remove backups older than specified days"""
        try:
            if not self.service:
                return 0

            folder_id = folder_id or self.config.get("folder_id")
            if not folder_id:
                return 0

            from datetime import datetime, timedelta

            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()

            # Query for old files
            query = f"parents='{folder_id}' and createdTime<'{cutoff_date}' and trashed=false"
            results = (
                self.service.files()
                .list(q=query, spaces="drive", fields="files(id, name, createdTime)", pageSize=10)
                .execute()
            )

            files = results.get("files", [])
            deleted_count = 0

            for file in files:
                try:
                    self.service.files().delete(fileId=file["id"]).execute()
                    logger.info(f"Deleted old backup: {file['name']}")
                    deleted_count += 1
                except Exception as e:
                    logger.warning(f"Failed to delete {file['name']}: {e}")

            return deleted_count

        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return 0

    def run_archival(self) -> bool:
        """Run complete archival cycle"""
        if not self.config.get("gdrive_enabled"):
            logger.info("Google Drive archival disabled in config")
            return False

        logger.info("=" * 70)
        logger.info("GOOGLE DRIVE ARCHIVAL CYCLE STARTING")
        logger.info("=" * 70)

        # Authenticate
        if not self.authenticate():
            return False

        # Create archive
        archive_name = f"scientific_notebook_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
        archive_data = self.create_archive(archive_name)
        if not archive_data:
            return False

        # Upload
        if not self.upload_to_gdrive(archive_data, archive_name):
            return False

        # Cleanup old backups
        retention_days = self.config.get("retention_days", 90)
        deleted = self.cleanup_old_backups(days=retention_days)
        if deleted > 0:
            logger.info(f"Cleaned up {deleted} old backups (retention: {retention_days} days)")

        logger.info("=" * 70)
        logger.info("✅ ARCHIVAL CYCLE COMPLETE")
        logger.info("=" * 70)
        return True


def main():
    """Main entry point"""
    archiver = GDriveArchiver()
    success = archiver.run_archival()
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
