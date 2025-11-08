# YouTube API OAuth2 Setup Guide

**Framework:** H0M (Honest Zero-Mistake Mode)
**Correlation ID:** youtube-oauth2-setup-20251103
**Target:** CU field agent for `/tmp/youtube_uploader.py` integration

---

## Overview

This guide provides step-by-step instructions for setting up OAuth2 authentication for YouTube Data API v3, required for automated video uploads via `/tmp/youtube_uploader.py`.

---

## Prerequisites

- Google Cloud Platform (GCP) account
- Google account with YouTube channel
- Python 3.x with pip installed

---

## Phase 1: Enable YouTube Data API v3 in GCP

### Step 1.1: Create or Select GCP Project

```bash
# Open Google Cloud Console
open https://console.cloud.google.com/

# Create new project or select existing one
# Project Name: aican-youtube-automation (example)
# Project ID: aican-youtube-automation-001 (example)
```

### Step 1.2: Enable YouTube Data API v3

```bash
# Navigate to APIs & Services > Library
# Search for "YouTube Data API v3"
# Click "ENABLE"

# Or use gcloud CLI:
gcloud services enable youtube.googleapis.com --project=aican-youtube-automation-001
```

### Step 1.3: Configure OAuth Consent Screen

1. Navigate to: **APIs & Services > OAuth consent screen**
2. Select **External** user type (for personal use)
3. Fill in required fields:
   - **App name:** AiCan YouTube Uploader
   - **User support email:** your-email@example.com
   - **Developer contact:** your-email@example.com
4. Click **Save and Continue**
5. Add scopes: `https://www.googleapis.com/auth/youtube.upload`
6. Add test users: your-google-account@gmail.com
7. Click **Save and Continue**

---

## Phase 2: Create OAuth2 Credentials

### Step 2.1: Create OAuth2 Client ID

1. Navigate to: **APIs & Services > Credentials**
2. Click **+ CREATE CREDENTIALS** > **OAuth client ID**
3. Application type: **Desktop app**
4. Name: `aican-youtube-uploader-desktop`
5. Click **Create**
6. Download JSON file (e.g., `client_secret_123456.json`)

### Step 2.2: Save Credentials File

```bash
# Move credentials to secure location
mkdir -p ~/.aican/credentials
mv ~/Downloads/client_secret_*.json ~/.aican/credentials/youtube_oauth_client.json

# Set restrictive permissions
chmod 600 ~/.aican/credentials/youtube_oauth_client.json
```

---

## Phase 3: Install Python Dependencies

```bash
# Install required libraries
pip3 install --upgrade google-api-python-client google-auth-oauthlib google-auth-httplib2

# Verify installation
python3 -c "import googleapiclient.discovery; import google_auth_oauthlib.flow; print('✅ Dependencies installed')"
```

---

## Phase 4: Test OAuth2 Authentication Flow

### Step 4.1: Create Test Script

Create `/tmp/test_youtube_auth.py`:

```python
#!/usr/bin/env python3
"""Test YouTube OAuth2 authentication"""

import os
from google_auth_oauthlib.flow import InstalledAppFlow

# OAuth2 scope for YouTube uploads
SCOPES = ['https://www.googleapis.com/auth/youtube.upload']

def test_auth():
    """Test OAuth2 flow"""

    credentials_path = os.path.expanduser('~/.aican/credentials/youtube_oauth_client.json')

    if not os.path.exists(credentials_path):
        print(f"❌ Credentials file not found: {credentials_path}")
        return False

    print(f"✅ Credentials file found: {credentials_path}")
    print("")
    print("Starting OAuth2 flow...")
    print("Browser window will open for authorization")
    print("")

    # Run OAuth2 flow
    flow = InstalledAppFlow.from_client_secrets_file(
        credentials_path,
        SCOPES
    )

    credentials = flow.run_local_server(port=8080)

    print("")
    print("✅ Authorization successful!")
    print(f"Access token: {credentials.token[:20]}...")
    print(f"Token expiry: {credentials.expiry}")
    print("")
    print("Token will be saved to ~/.aican/credentials/youtube_token.pickle")

    # Save token for future use
    import pickle
    token_path = os.path.expanduser('~/.aican/credentials/youtube_token.pickle')
    with open(token_path, 'wb') as token_file:
        pickle.dump(credentials, token_file)

    os.chmod(token_path, 0o600)
    print(f"✅ Token saved: {token_path}")

    return True

if __name__ == '__main__':
    test_auth()
```

### Step 4.2: Run Test Script

```bash
chmod +x /tmp/test_youtube_auth.py
python3 /tmp/test_youtube_auth.py

# Expected output:
# ✅ Credentials file found: ~/.aican/credentials/youtube_oauth_client.json
# Starting OAuth2 flow...
# Browser window will open for authorization
# [Browser opens, user authorizes app]
# ✅ Authorization successful!
# ✅ Token saved: ~/.aican/credentials/youtube_token.pickle
```

---

## Phase 5: Integrate with `/tmp/youtube_uploader.py`

### Step 5.1: Add Authentication Function

Add this function to `/tmp/youtube_uploader.py`:

```python
import pickle
import os
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/youtube.upload']

def get_authenticated_service():
    """
    Authenticate and return YouTube API service

    Returns:
        googleapiclient.discovery.Resource: Authenticated YouTube API service
    """

    credentials_path = os.path.expanduser('~/.aican/credentials/youtube_oauth_client.json')
    token_path = os.path.expanduser('~/.aican/credentials/youtube_token.pickle')

    credentials = None

    # Load saved token if exists
    if os.path.exists(token_path):
        with open(token_path, 'rb') as token_file:
            credentials = pickle.load(token_file)

    # Refresh or get new token
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                credentials_path,
                SCOPES
            )
            credentials = flow.run_local_server(port=8080)

        # Save token
        with open(token_path, 'wb') as token_file:
            pickle.dump(credentials, token_file)

    # Build YouTube service
    youtube = build('youtube', 'v3', credentials=credentials)

    return youtube
```

### Step 5.2: Add Video Upload Function

```python
from googleapiclient.http import MediaFileUpload

def upload_video_to_youtube(youtube, video_path, metadata):
    """
    Upload video to YouTube

    Args:
        youtube: Authenticated YouTube API service
        video_path: Path to video file
        metadata: Dict with title, description, tags, madeForKids

    Returns:
        dict: {'video_id': str, 'url': str}
    """

    body = {
        'snippet': {
            'title': metadata['title'],
            'description': metadata['description'],
            'tags': metadata['tags'],
            'categoryId': '22'  # People & Blogs
        },
        'status': {
            'privacyStatus': 'private',  # Start with private for safety
            'selfDeclaredMadeForKids': metadata['madeForKids']
        }
    }

    # Use resumable upload for reliability
    media = MediaFileUpload(
        video_path,
        chunksize=-1,
        resumable=True,
        mimetype='video/*'
    )

    request = youtube.videos().insert(
        part='snippet,status',
        body=body,
        media_body=media
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"Upload progress: {int(status.progress() * 100)}%")

    video_id = response['id']
    video_url = f"https://www.youtube.com/watch?v={video_id}"

    return {
        'video_id': video_id,
        'url': video_url
    }
```

### Step 5.3: Add Subtitle Upload Function

```python
from googleapiclient.http import MediaFileUpload

def upload_subtitles(youtube, video_id, srt_path, language='en'):
    """
    Upload SRT subtitles to YouTube video

    Args:
        youtube: Authenticated YouTube API service
        video_id: YouTube video ID
        srt_path: Path to SRT file
        language: Language code (default: 'en')

    Returns:
        dict: {'caption_id': str}
    """

    body = {
        'snippet': {
            'videoId': video_id,
            'language': language,
            'name': f'{language} (auto-generated)',
            'isDraft': False
        }
    }

    media = MediaFileUpload(srt_path, mimetype='text/plain')

    request = youtube.captions().insert(
        part='snippet',
        body=body,
        media_body=media
    )

    response = request.execute()

    return {
        'caption_id': response['id']
    }
```

---

## Phase 6: H0M Validation Checklist

Before declaring OAuth2 integration complete, verify:

```bash
# Test 1: Credentials file exists
[ -f ~/.aican/credentials/youtube_oauth_client.json ] && echo "✅ Credentials exist" || echo "❌ Missing credentials"

# Test 2: Token file exists
[ -f ~/.aican/credentials/youtube_token.pickle ] && echo "✅ Token exists" || echo "❌ Missing token"

# Test 3: Dependencies installed
python3 -c "import googleapiclient.discovery; import google_auth_oauthlib.flow; print('✅ Dependencies installed')" 2>/dev/null || echo "❌ Dependencies missing"

# Test 4: Test upload (private video, safe)
# Run /tmp/youtube_uploader.py with test video
# Verify video appears in YouTube Studio
# Verify video is PRIVATE (not public)
# Verify Made-for-Kids flag is set correctly
# Verify SRT subtitles are attached

# Test 5: Cleanup test video
# Delete test video from YouTube Studio after validation
```

---

## Security Best Practices

1. **Never commit credentials to git:**
   ```bash
   echo "~/.aican/credentials/" >> ~/.gitignore
   ```

2. **Use service accounts for production:**
   - For production deployments, use service account credentials instead of OAuth2
   - Service accounts don't require browser-based authorization

3. **Rotate tokens regularly:**
   - OAuth2 tokens expire
   - Implement refresh token logic (included in Step 5.1)

4. **Set restrictive permissions:**
   ```bash
   chmod 600 ~/.aican/credentials/*
   ```

5. **Use environment variables for paths:**
   ```bash
   export YOUTUBE_CREDENTIALS_PATH=~/.aican/credentials/youtube_oauth_client.json
   export YOUTUBE_TOKEN_PATH=~/.aican/credentials/youtube_token.pickle
   ```

---

## Troubleshooting

### Error: "redirect_uri_mismatch"

**Cause:** OAuth2 redirect URI not configured correctly

**Fix:**
1. Go to GCP Console > APIs & Services > Credentials
2. Edit OAuth2 client
3. Add authorized redirect URI: `http://localhost:8080/`

### Error: "insufficient permissions"

**Cause:** OAuth2 scope not requested

**Fix:**
1. Delete `~/.aican/credentials/youtube_token.pickle`
2. Re-run authentication flow
3. Ensure `youtube.upload` scope is requested

### Error: "The request cannot be completed because you have exceeded your quota"

**Cause:** YouTube Data API v3 has daily upload quota limits

**Fix:**
1. Check quota usage: GCP Console > APIs & Services > YouTube Data API v3 > Quotas
2. Default quota: 10,000 units/day
3. Video upload costs: ~1600 units
4. Request quota increase if needed: GCP Console > Quotas > Request increase

---

## Next Steps for CU Field Agent

1. Complete Phase 1-4 to set up OAuth2 authentication
2. Integrate Phase 5 functions into `/tmp/youtube_uploader.py`
3. Run H0M validation checklist (Phase 6)
4. Post STATUS to Team Bus with evidence:
   - Screenshot of successful test upload
   - YouTube video ID of private test video
   - Confirmation of Made-for-Kids flag set correctly
   - Confirmation of SRT subtitles attached
5. Coordinate with CC1 for production deployment

---

**Documentation Status:** READY
**Target Agent:** CU
**Blocker Removed:** OAuth2 setup instructions complete
**Framework Compliance:** H0M (validation checklist included)

**Awaiting:** CU field agent execution
