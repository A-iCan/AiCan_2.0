# Google Drive Archive Setup Guide

## Quick Setup (Choose One Method)

### Method 1: rclone (Recommended - Fastest)

```bash
# Install rclone
brew install rclone

# Configure Google Drive
rclone config
# Follow prompts:
#   n) New remote
#   name: gdrive
#   storage: drive
#   client_id: (leave blank for default)
#   client_secret: (leave blank for default)
#   scope: drive
#   root_folder_id: (leave blank)
#   service_account_file: (leave blank)
#   Use auto config? Y
#   Configure as Shared Drive? N
#   y) Yes this is OK

# Test connection
rclone lsd gdrive:
```

### Method 2: PyDrive2 (Python)

```bash
# Install PyDrive2
pip install PyDrive2

# Setup OAuth credentials
# 1. Go to: https://console.cloud.google.com/
# 2. Create project → Enable Google Drive API
# 3. Create OAuth 2.0 credentials
# 4. Download as credentials.json
# 5. Place in scripts/ directory
```

## Usage

### Automated Cleanup (Archives bus, projects, archive)
```bash
./scripts/cleanup_and_archive.sh
```

### Manual Archive
```bash
# Archive specific directory
python3 scripts/archive_to_gdrive.py \
  --source bus \
  --target "DevAge Archive/bus"

# Archive with options
python3 scripts/archive_to_gdrive.py \
  --source projects \
  --target "DevAge Archive/projects" \
  --keep-local  # Keep local copy after upload
```

## Current Large Files to Archive

- `bus/`: 528MB (505MB backup file)
- `projects/`: 982MB
- `blackjack-multiplayer-ais/`: 365MB
- `archive/`: 33MB

Total: ~1.9GB can be archived

