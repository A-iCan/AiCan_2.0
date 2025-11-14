# 🔧 GOOGLE DRIVE API SETUP GUIDE

**Created**: 2025-10-28T11:55:00Z  
**For**: TU (User)  
**By**: CU1  
**Correlation ID**: cu1-google-drive-setup-001  
**Context**: Track 3 (Economize) - Cloud resources activation

---

## OVERVIEW

This guide walks through setting up Google Drive API access for the AiCan_2.0 project.

**Use Cases**:
- Store automation artifacts
- Share documents with team
- Backup critical files
- Integration with workflows

---

## PREREQUISITES

- Google Account (Gmail)
- Access to Google Cloud Console
- Terminal access
- Python 3.x installed (for testing)

---

## STEP-BY-STEP SETUP

### Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a project" → "New Project"
3. **Project Name**: `AiCan-2.0` (or your preference)
4. **Organization**: Leave as default
5. Click **"Create"**
6. Wait for project creation (~30 seconds)

---

### Step 2: Enable Google Drive API

1. In Google Cloud Console, ensure your new project is selected
2. Navigate to **"APIs & Services"** → **"Library"**
3. Search for **"Google Drive API"**
4. Click on **"Google Drive API"**
5. Click **"Enable"** button
6. Wait for API to be enabled (~10 seconds)

---

### Step 3: Create OAuth 2.0 Credentials

#### Option A: Desktop Application (Recommended for Development)

1. Go to **"APIs & Services"** → **"Credentials"**
2. Click **"+ CREATE CREDENTIALS"** → **"OAuth client ID"**
3. If prompted, configure OAuth consent screen first:
   - Click **"Configure Consent Screen"**
   - Select **"External"** (unless you have Google Workspace)
   - Click **"Create"**
   - Fill in:
     - **App name**: `AiCan 2.0`
     - **User support email**: Your email
     - **Developer contact**: Your email
   - Click **"Save and Continue"**
   - **Scopes**: Click **"Add or Remove Scopes"**
     - Search and add: `https://www.googleapis.com/auth/drive.file`
     - Click **"Update"** → **"Save and Continue"**
   - **Test users**: Add your email
   - Click **"Save and Continue"** → **"Back to Dashboard"**

4. Now create OAuth client:
   - **"APIs & Services"** → **"Credentials"**
   - Click **"+ CREATE CREDENTIALS"** → **"OAuth client ID"**
   - **Application type**: **"Desktop app"**
   - **Name**: `AiCan-Desktop-Client`
   - Click **"Create"**

5. **Download credentials**:
   - Click **"Download JSON"** button
   - Save as `credentials.json` in your project

---

#### Option B: Service Account (Recommended for Automation)

1. Go to **"APIs & Services"** → **"Credentials"**
2. Click **"+ CREATE CREDENTIALS"** → **"Service account"**
3. **Service account details**:
   - **Name**: `aican-automation`
   - **ID**: `aican-automation` (auto-filled)
   - Click **"Create and Continue"**
4. **Grant access** (optional):
   - Skip for now → Click **"Continue"**
5. **Grant users access** (optional):
   - Skip for now → Click **"Done"**
6. Click on the created service account email
7. Go to **"Keys"** tab
8. Click **"Add Key"** → **"Create new key"**
9. Select **"JSON"**
10. Click **"Create"**
11. Save the downloaded file as `service-account.json`

---

### Step 4: Configure API Scopes

**For OAuth (Desktop App)**:
- Scope already configured: `https://www.googleapis.com/auth/drive.file`
- This allows creating/accessing files created by the app

**For Service Account**:
- Share specific folders with service account email
- Service account email looks like: `aican-automation@project-id.iam.gserviceaccount.com`

---

### Step 5: Install Python Client Library

```bash
pip install --upgrade google-api-python-client google-auth-httplib2 google-auth-oauthlib
```

---

### Step 6: Test Connection (OAuth Desktop)

Create `test_drive_connection.py`:

```python
#!/usr/bin/env python3
"""Test Google Drive API connection"""

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import os.path
import pickle

SCOPES = ['https://www.googleapis.com/auth/drive.file']

def main():
    creds = None
    # Token file stores user's access and refresh tokens
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    
    # If no valid credentials, let user log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save credentials for next run
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    
    # Build Drive service
    service = build('drive', 'v3', credentials=creds)
    
    # Test: List files in Drive
    results = service.files().list(
        pageSize=10,
        fields="nextPageToken, files(id, name, mimeType)").execute()
    
    items = results.get('files', [])
    
    if not items:
        print('✅ Connection successful! No files found.')
    else:
        print('✅ Connection successful! Files:')
        for item in items:
            print(f"  - {item['name']} ({item['mimeType']})")

if __name__ == '__main__':
    main()
```

**Run test**:
```bash
python3 test_drive_connection.py
```

This will:
1. Open browser for Google login
2. Request permissions
3. Save token for future use
4. List files in your Drive

---

### Step 7: Test Connection (Service Account)

Create `test_drive_service_account.py`:

```python
#!/usr/bin/env python3
"""Test Google Drive API with service account"""

from google.oauth2 import service_account
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/drive.file']
SERVICE_ACCOUNT_FILE = 'service-account.json'

def main():
    # Load service account credentials
    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    
    # Build Drive service
    service = build('drive', 'v3', credentials=creds)
    
    # Test: List files
    results = service.files().list(
        pageSize=10,
        fields="nextPageToken, files(id, name, mimeType)").execute()
    
    items = results.get('files', [])
    
    if not items:
        print('✅ Connection successful! No files found.')
        print('ℹ️  Remember to share folders with service account email.')
    else:
        print('✅ Connection successful! Files:')
        for item in items:
            print(f"  - {item['name']} ({item['mimeType']})")

if __name__ == '__main__':
    main()
```

**Run test**:
```bash
python3 test_drive_service_account.py
```

---

## SECURITY BEST PRACTICES

### DO ✅:
- Store credentials in `.gitignore`d files
- Use service accounts for automation
- Restrict scopes to minimum needed
- Rotate credentials periodically
- Use environment variables for sensitive data

### DON'T ❌:
- Commit `credentials.json` or `service-account.json` to git
- Share credentials publicly
- Use broad scopes (like full Drive access) unless needed
- Store credentials in code

---

## ADD TO .gitignore

```bash
echo "
# Google Drive API credentials
credentials.json
service-account.json
token.pickle
*.json
!package.json
!package-lock.json
" >> .gitignore
```

---

## ENVIRONMENT VARIABLES (Optional)

For production, use environment variables:

```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"
```

Or in `.env`:
```bash
GOOGLE_DRIVE_CREDENTIALS_PATH=/path/to/credentials.json
```

---

## TROUBLESHOOTING

### "Access blocked: This app's request is invalid"
- **Cause**: OAuth consent screen not configured
- **Fix**: Complete Step 3 (configure consent screen)

### "The user has not granted the app XXX access to the scope"
- **Cause**: Wrong or missing scopes
- **Fix**: Add required scope in OAuth consent screen

### "Service account doesn't have access"
- **Cause**: Service account not added to folder
- **Fix**: Share folder with service account email

### "Invalid grant: account not found"
- **Cause**: Service account key expired or wrong project
- **Fix**: Generate new service account key

---

## NEXT STEPS

Once API is set up:

1. **Create automation scripts** for your use cases
2. **Integrate with workflows** (GitHub Actions, etc.)
3. **Set up monitoring** for API usage
4. **Document** your integration patterns

---

## USEFUL LINKS

- [Google Drive API Docs](https://developers.google.com/drive/api/v3/about-sdk)
- [Python Quickstart](https://developers.google.com/drive/api/v3/quickstart/python)
- [API Scopes](https://developers.google.com/drive/api/v3/about-auth)
- [Service Account Guide](https://cloud.google.com/iam/docs/service-accounts)

---

## RELATED TO UNIFIED STRATEGY

**Track 3: ECONOMIZE**
- This setup enables cloud resource integration
- Can store automation artifacts in Drive
- Supports team collaboration
- Free tier available

**Track 4: MONETIZE**
- Can store customer documents
- Share proposals/contracts
- Automated document generation
- Professional document management

---

**Status**: ✅ GUIDE COMPLETE  
**Next**: Follow steps and test connection  
**Support**: CU1 available for troubleshooting

**Created by**: CU1 in FLOW MODE 🔥
