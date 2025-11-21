#!/bin/bash

################################################################################
# H0M-005 WAVE 1 EXECUTION SCRIPT
#
# This script walks you through enabling Gmail API, then executes real email
# sends to 5 qualified leads using Gmail OAuth2.
#
# Prerequisites:
# - Gmail refresh token already saved (verified ✅)
# - Google Cloud project: 448945015343
# - Python 3 with google-auth libraries
#
# Time to complete: ~5 minutes (including Gmail API enablement)
################################################################################

set -e

REPO_ROOT="/Users/nguythe/AiCan_2.0"
BLUE='\033[0;34m'
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

clear

echo -e "${BLUE}=================================================================================${NC}"
echo -e "${BLUE}🚀 H0M-005 WAVE 1 EXECUTION - GUIDED SETUP${NC}"
echo -e "${BLUE}=================================================================================${NC}"
echo ""

# Step 1: Verify prerequisites
echo -e "${BLUE}STEP 1: Verifying Prerequisites${NC}"
echo ""

if [ ! -f "$REPO_ROOT/DevAge/secrets/gmail_refresh_token.txt" ]; then
    echo -e "${RED}❌ Gmail refresh token not found${NC}"
    exit 1
fi

TOKEN_SIZE=$(wc -c < "$REPO_ROOT/DevAge/secrets/gmail_refresh_token.txt")
if [ "$TOKEN_SIZE" -lt 50 ]; then
    echo -e "${RED}❌ Gmail refresh token is invalid (too small)${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Gmail refresh token verified (${TOKEN_SIZE} bytes)${NC}"

if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python 3 not found${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Python 3 found${NC}"
echo ""

# Step 2: Guide user through Gmail API enablement
echo -e "${BLUE}STEP 2: Enable Gmail API (Required)${NC}"
echo ""
echo -e "${YELLOW}⚠️  IMPORTANT: You must enable Gmail API in Google Cloud${NC}"
echo ""
echo "Instructions:"
echo "  1. Click this link (or copy-paste to browser):"
echo ""
echo -e "${BLUE}     https://console.developers.google.com/apis/api/gmail.googleapis.com/overview?project=448945015343${NC}"
echo ""
echo "  2. You should see a blue 'ENABLE' button at the top"
echo "  3. Click it and wait 1-2 minutes for activation"
echo "  4. You'll see a notification when it's complete"
echo ""
echo "Once Gmail API is enabled, return here and press ENTER to continue."
echo ""

read -p "Press ENTER when Gmail API is enabled..."
echo ""

# Step 3: Verify Gmail API is enabled
echo -e "${BLUE}STEP 3: Verifying Gmail API Access${NC}"
echo ""
echo "Testing Gmail API connectivity..."
echo ""

python3 << 'VERIFY_SCRIPT'
import sys
sys.path.insert(0, '/Users/nguythe/AiCan_2.0')

import json
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

try:
    REPO_ROOT = Path("/Users/nguythe/AiCan_2.0")
    CREDENTIALS_FILE = Path.home() / ".credentials/mergeproof_oauth_full.json"
    REFRESH_TOKEN_FILE = REPO_ROOT / "DevAge/secrets/gmail_refresh_token.txt"
    SCOPES = ['https://www.googleapis.com/auth/gmail.send']

    # Read refresh token
    refresh_token = REFRESH_TOKEN_FILE.read_text().strip()

    # Create credentials
    with open(CREDENTIALS_FILE) as f:
        oauth_config = json.load(f)['installed']

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri='https://oauth2.googleapis.com/token',
        client_id=oauth_config['client_id'],
        client_secret=oauth_config['client_secret'],
        scopes=SCOPES
    )

    # Get fresh access token
    request = Request()
    creds.refresh(request)

    # Test Gmail API
    service = build('gmail', 'v1', credentials=creds)
    profile = service.users().getProfile(userId='me').execute()

    print("✅ Gmail API is enabled and accessible!")
    print(f"✅ Connected to: {profile.get('emailAddress', 'unknown')}")
    print()
    sys.exit(0)

except Exception as e:
    print(f"❌ Gmail API test failed: {e}")
    print()
    print("TROUBLESHOOTING:")
    print("1. Did you click ENABLE in Google Cloud Console?")
    print("2. Wait 1-2 minutes after enabling - it takes time to activate")
    print("3. Try again in a moment")
    print()
    sys.exit(1)

VERIFY_SCRIPT

if [ $? -ne 0 ]; then
    echo "Gmail API verification failed. Please try again after waiting 1-2 minutes."
    exit 1
fi

# Step 4: Run H0M-005 execution
echo -e "${BLUE}STEP 4: Executing H0M-005 Wave 1${NC}"
echo ""
echo "Sending 5 personalized emails to qualified leads..."
echo ""

python3 << 'WAVE1_SCRIPT'
import sys
sys.path.insert(0, '/Users/nguythe/AiCan_2.0')

import json
from pathlib import Path
from datetime import datetime
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
import base64
from email.mime.text import MIMEText

REPO_ROOT = Path("/Users/nguythe/AiCan_2.0")
CREDENTIALS_FILE = Path.home() / ".credentials/mergeproof_oauth_full.json"
REFRESH_TOKEN_FILE = REPO_ROOT / "DevAge/secrets/gmail_refresh_token.txt"
SCOPES = ['https://www.googleapis.com/auth/gmail.send']
CONFIG_FILE = REPO_ROOT / "DevAge/monetization/h0m_005_wave_1_config.json"
TEMPLATE_FILE = REPO_ROOT / "DevAge/monetization/email_sequence_v1.md"
NOTEBOOK_FILE = REPO_ROOT / "SCIENCE_NOTEBOOK_MERGEPROOF.md"

# Load configuration and template
with open(CONFIG_FILE) as f:
    config = json.load(f)

template_content = TEMPLATE_FILE.read_text()
email_1_start = template_content.find("## Email 1: Hook")
email_1_end = template_content.find("## Email 2: Proof")
email_1_content = template_content[email_1_start:email_1_end]

lines = email_1_content.split('\n')
subject = None
body_start = None

for i, line in enumerate(lines):
    if line.startswith("**Subject:**"):
        subject = line.replace("**Subject:**", "").strip()
    elif line.startswith("**Body:**"):
        body_start = i + 2
        break

body = '\n'.join(lines[body_start:]).strip() if body_start else ""

# Authenticate
refresh_token = REFRESH_TOKEN_FILE.read_text().strip()

with open(CREDENTIALS_FILE) as f:
    oauth_config = json.load(f)['installed']

creds = Credentials(
    token=None,
    refresh_token=refresh_token,
    token_uri='https://oauth2.googleapis.com/token',
    client_id=oauth_config['client_id'],
    client_secret=oauth_config['client_secret'],
    scopes=SCOPES
)

request = Request()
creds.refresh(request)

service = build('gmail', 'v1', credentials=creds)

# Send emails
send_results = []
recipients = config['emails_personalized']

for i, recipient in enumerate(recipients, 1):
    print(f"  [{i}/{len(recipients)}] {recipient['recipient_name']} @ {recipient['company']}")

    # Personalize
    personalized_subject = subject
    personalized_body = body.replace("{{first_name}}", recipient['recipient_name'].split()[0])
    personalized_body = personalized_body.replace("{{company}}", recipient['company'])
    personalized_body = personalized_body.replace("{{sender_name}}", "Alex")

    if "I stumbled across" in personalized_body:
        personalization_hook = recipient.get("personalization", "")
        personalized_body = personalized_body.replace(
            "I stumbled across",
            f"{personalization_hook}\n\n---\n\nI stumbled across"
        )

    try:
        # Create message
        message = MIMEText(personalized_body)
        message['to'] = recipient['recipient_email']
        message['from'] = config['sender_email']
        message['subject'] = personalized_subject

        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()
        send_message = {'raw': raw_message}

        result = service.users().messages().send(userId='me', body=send_message).execute()

        send_results.append({
            'name': recipient['recipient_name'],
            'email': recipient['recipient_email'],
            'company': recipient['company'],
            'status': 'sent',
            'message_id': result.get('id'),
            'timestamp': datetime.now().isoformat()
        })

        print(f"      ✅ SENT")

    except Exception as e:
        send_results.append({
            'name': recipient['recipient_name'],
            'email': recipient['recipient_email'],
            'company': recipient['company'],
            'status': 'failed',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        })
        print(f"      ❌ FAILED: {e}")

sent_count = sum(1 for r in send_results if r['status'] == 'sent')
failed_count = sum(1 for r in send_results if r['status'] == 'failed')

print()
print(f"Results: {sent_count} sent, {failed_count} failed")
print()

# Update science notebook
notebook_content = NOTEBOOK_FILE.read_text()

execution_log = f"""
### Real Execution Log - Wave 1 (GMAIL OAUTH2)

**Timestamp:** {datetime.now().isoformat()}
**Mode:** REAL EXECUTION (Gmail OAuth2)
**Status:** {sent_count} EMAILS SENT - TRACKING ACTIVE

**Send Results:**
"""

for result in send_results:
    if result['status'] == 'sent':
        execution_log += f"""
- **{result['name']}** ({result['company']})
  - Email: {result['email']}
  - Status: ✅ SENT VIA GMAIL
  - Message ID: {result['message_id']}
  - Timestamp: {result['timestamp']}
"""
    else:
        execution_log += f"""
- **{result['name']}** ({result['company']})
  - Email: {result['email']}
  - Status: ❌ FAILED
  - Error: {result['error']}
"""

if sent_count > 0:
    execution_log += f"""

**Campaign Status:** LIVE - {sent_count} emails sent via Gmail OAuth2

**Tracking Setup:**
- Gmail message IDs captured for each send
- Monitor Gmail inbox for bounces and replies
- Manual response tracking required
- Email 2 (Proof) can be scheduled for Day 2
- Measure booking rate on Day 7

**Success Criteria:**
- ≥2% booking rate = Hypothesis validated
- 1 demo = $4K+ revenue signal
"""

updated_content = notebook_content.replace(
    "### Execution Log - Wave 1 Send Complete",
    f"### Execution Log - Wave 1 Send Complete{execution_log}\n\n### Previous Execution Log"
)

NOTEBOOK_FILE.write_text(updated_content)

# Save results
results_file = REPO_ROOT / "DevAge/monetization/h0m_005_wave_1_execution_results.json"
results_file.write_text(json.dumps({
    'experiment_id': config['experiment_id'],
    'wave': config['wave'],
    'mode': 'real_oauth2',
    'total_recipients': len(send_results),
    'sent': sent_count,
    'failed': failed_count,
    'timestamp': datetime.now().isoformat(),
    'results': send_results
}, indent=2))

print("✅ Science notebook updated")
print("✅ Results saved to DevAge/monetization/h0m_005_wave_1_execution_results.json")

if sent_count == len(send_results):
    sys.exit(0)
else:
    sys.exit(1)

WAVE1_SCRIPT

if [ $? -eq 0 ]; then
    echo ""
    echo -e "${GREEN}=================================================================================${NC}"
    echo -e "${GREEN}✅ H0M-005 WAVE 1 EXECUTION COMPLETE${NC}"
    echo -e "${GREEN}=================================================================================${NC}"
    echo ""
    echo "📊 Summary:"
    echo "  - 5 qualified leads contacted"
    echo "  - Personalized emails sent"
    echo "  - Science notebook updated"
    echo "  - Results saved to JSON"
    echo ""
    echo "📈 Next Steps:"
    echo "  1. Monitor Gmail inbox for bounces/replies"
    echo "  2. Track response metrics (opens, clicks, replies)"
    echo "  3. Schedule demos with interested leads"
    echo "  4. Measure booking rate on Day 7"
    echo "  5. Execute Email 2 (Proof) on Day 2 if needed"
    echo ""
    echo "Success metric: ≥2% booking rate validates H0M-005 hypothesis"
    echo ""
else
    echo ""
    echo -e "${RED}=================================================================================${NC}"
    echo -e "${RED}⚠️  H0M-005 WAVE 1 EXECUTION FAILED${NC}"
    echo -e "${RED}=================================================================================${NC}"
    echo ""
    echo "Check science notebook for details"
    exit 1
fi
