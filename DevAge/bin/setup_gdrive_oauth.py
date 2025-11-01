#!/usr/bin/env python3
"""
Google Drive OAuth Setup Helper
Guides you through setting up Google Drive authentication
"""

import sys
import webbrowser
from pathlib import Path

CONFIG_DIR = Path("/Users/nguythe/DevAge/config/gdrive")

print(
    """
╔════════════════════════════════════════════════════════════════╗
║         Google Drive OAuth Setup for Scientific Notebook       ║
╚════════════════════════════════════════════════════════════════╝

This will set up authentication for automated Google Drive backups.

STEPS:
------
1. Go to: https://console.cloud.google.com/
2. Create a new project named "AiCan Scientific Notebook"
3. Enable Google Drive API
4. Create OAuth 2.0 Desktop Application credentials
5. Download credentials.json
6. Save it to: {config_dir}/credentials.json
7. Run: python3 archive_to_gdrive.py

The app will open your browser to authorize on first run.

NOTES:
------
- Store folder ID in: {config_file}
- To find folder ID: right-click folder in GDrive > "Get link"
- Extract ID from URL: https://drive.google.com/drive/folders/FOLDER_ID
- Keep credentials.json private (don't commit to git)

Questions? See: https://developers.google.com/drive/api/quickstart/python
""".format(
        config_dir=CONFIG_DIR, config_file=CONFIG_DIR / "gdrive_config.json"
    )
)
