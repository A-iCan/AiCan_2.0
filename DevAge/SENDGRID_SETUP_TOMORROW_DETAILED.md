# SendGrid Email Infrastructure Setup — Complete Implementation Guide

**Date:** 2025-11-21 (Prepare tonight), Execute 2025-11-22 (Tomorrow morning)
**Owner:** CC2
**Duration:** 45 minutes total
**Purpose:** Enable Phase 2 email execution (warm intros + cold emails)
**Status:** Ready for immediate implementation

---

## Timeline (Tomorrow Morning)

| Time | Task | Duration | Owner |
|------|------|----------|-------|
| 6:00 am | Start setup | — | CC2 |
| 6:05 am | Create SendGrid account | 5 min | CC2 |
| 6:10 am | Generate API key | 5 min | CC2 |
| 6:15 am | Verify sender email | 5 min | CC2 |
| 6:20 am | Create tracking template | 15 min | CC2 |
| 6:35 am | Run validation test | 10 min | CC2 |
| 6:45 am | Ready for Phase 2 | ✅ | CC2 |

---

## Step 1: Create SendGrid Account (5 min)

### 1.1 Navigate to SendGrid
```
URL: https://app.sendgrid.com/signup
```

### 1.2 Sign Up Form
Fill in:
- **Email:** Your work email (same one user will use for response tracking)
- **Password:** Strong password (save in 1Password or similar)
- **Company:** AiCan
- **Intended Use:** Email marketing / Customer communication

### 1.3 Verify Email
SendGrid sends verification email. **Click the link to verify.**

### 1.4 Security Questions (Skip if not required)
If asked, skip advanced security — we don't need it for testing/staging

---

## Step 2: Generate API Key (5 min)

### 2.1 Navigate to API Keys
```
Dashboard → Settings → API Keys
```

### 2.2 Create New API Key
- **Name:** `AiCan_Phase2_Lead_Outreach` (for clarity)
- **Permissions:** Choose "Restricted Access"
- **Restricted Permissions:** Select:
  - ✅ Mail Send
  - ✅ Mail Settings (read)
  - ✅ Tracking (read)
  - ❌ Everything else (not needed)

### 2.3 Save API Key
```
Copy the key immediately (SendGrid only shows it once)

Store in: ~/.sendgrid_key (chmod 600)
  OR
Store in: /Users/nguythe/AiCan_2.0/.env.local
  Format: SENDGRID_API_KEY=SG.xxxxxxxxxxxxxxxxxxxx
```

**Important:** Never commit `.env.local` to git (already in .gitignore)

---

## Step 3: Verify Sender Email (5 min)

### 3.1 Navigate to Sender Verification
```
Dashboard → Settings → Sender Verification (or Sender Authentication)
```

### 3.2 Add Sender Email
- **Email:** Your work email (e.g., your@company.com)
- **Display Name:** Your Name (or "AiCan Team")
- **Reply-To Email:** Same email

### 3.3 Verify Email
SendGrid sends verification email. **Click the link in the email.**

### 3.4 Confirmation
Once verified, you'll see a checkmark next to your sender email.

---

## Step 4: Create Response Tracking Template (15 min)

### 4.1 Google Sheets Setup (Recommended)

**Create new Google Sheet:**
```
Sheet name: "Phase2_Lead_Tracking"
File location: Google Drive → AiCan folder
```

**Column Headers:**
```
A: Date         | YYYY-MM-DD HH:MM:SS UTC
B: Lead_Name    | [First Last]
C: Company      | [Company name]
D: Email        | [contact@example.com]
E: Message_Sent | [Email 1/Email 2/Follow-up]
F: Status       | [Sent/Bounced/Opened/Clicked/Replied]
G: Reply_Date   | [YYYY-MM-DD HH:MM:SS UTC if replied]
H: Reply_Text   | [First 100 chars of reply]
I: Demo_Booked  | [Yes/No]
J: Demo_Date    | [YYYY-MM-DD HH:MM:SS if booked]
K: Notes        | [Any other relevant info]
```

**Example First Row:**
```
2025-11-22 09:15:00 UTC | John Smith | TechStart Inc | john@techstart.com | Email 1 | Sent | | | No | | Initial warm intro
```

### 4.2 Share Sheet with User + CC2
```
Send link to user and CC2
Permissions: Editor (both can update tracking)
```

### 4.3 Alternative: Zapier Automation (Optional, Advanced)

If user wants auto-tracking of opens/clicks:

1. Create Zapier account (free tier)
2. Connect SendGrid to Google Sheets
3. Zapier trigger: "Email Opened"
4. Zapier action: "Add Row to Google Sheet"
5. Map SendGrid fields to Sheet columns

*Note: Skip if time-constrained. Manual tracking works fine for Phase 2.*

---

## Step 5: Python Email Sending Setup (5 min)

### 5.1 Install SendGrid Python Library
```bash
pip install sendgrid>=6.10.0
```

### 5.2 Test Import
```bash
python3 -c "from sendgrid import SendGridAPIClient; print('✅ SendGrid imported successfully')"
```

### 5.3 Create Test Script (`/tmp/sendgrid_test.py`)

```python
#!/usr/bin/env python3
import os
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

# Get API key from environment
api_key = os.environ.get('SENDGRID_API_KEY')
if not api_key:
    print("❌ ERROR: SENDGRID_API_KEY not set")
    exit(1)

try:
    sg = SendGridAPIClient(api_key)

    # Create test email
    message = Mail(
        from_email='your@company.com',  # ← Update this
        to_emails='your@company.com',    # ← Send to yourself first
        subject='SendGrid Test - Phase 2 Setup',
        plain_text_content='Test email to verify SendGrid setup for Phase 2 lead outreach.',
        html_content='<strong>Test email</strong> to verify SendGrid setup for Phase 2 lead outreach.'
    )

    # Send
    response = sg.send(message)

    if response.status_code == 202:
        print(f"✅ SUCCESS: Email sent to yourself")
        print(f"   Status: {response.status_code}")
        print(f"   Message ID: {response.headers.get('Server', 'N/A')}")
    else:
        print(f"❌ FAILED: {response.status_code}")
        print(f"   Body: {response.body}")

except Exception as e:
    print(f"❌ ERROR: {str(e)}")
    exit(1)
```

### 5.4 Run Test Script
```bash
# Set API key from .env.local or export
export SENDGRID_API_KEY="SG.xxxxxxxxxxxxxxxxxxxx"

# Run test
python3 /tmp/sendgrid_test.py
```

**Expected Output:**
```
✅ SUCCESS: Email sent to yourself
   Status: 202
   Message ID: [some-id]
```

**Troubleshooting:**
- If 400 error: Check sender email is verified
- If 401 error: Check API key is correct
- If 403 error: Check API key has Mail Send permission

---

## Step 6: Production Email Sending Script (10 min)

Create `/Users/nguythe/AiCan_2.0/aican/email_sender_phase2.py`:

```python
#!/usr/bin/env python3
"""
Phase 2 Email Sender — Sends warm intros and cold emails via SendGrid

Usage:
    python3 aican/email_sender_phase2.py send_warm_intros leads.csv templates.md
    python3 aican/email_sender_phase2.py send_cold_batch leads.csv templates.md --count 50
"""

import os
import sys
import csv
import time
from datetime import datetime
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

class Phase2EmailSender:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.environ.get('SENDGRID_API_KEY')
        if not self.api_key:
            raise ValueError("SENDGRID_API_KEY not set")

        self.sg = SendGridAPIClient(self.api_key)
        self.sent_count = 0
        self.failed_count = 0
        self.log = []

    def send_email(self, to_email, subject, body, from_email='your@company.com'):
        """Send single email via SendGrid"""
        try:
            message = Mail(
                from_email=from_email,
                to_emails=to_email,
                subject=subject,
                plain_text_content=body,
                html_content=f"<p>{body.replace(chr(10), '<br>')}</p>"
            )

            response = self.sg.send(message)

            if response.status_code in [200, 202]:
                self.sent_count += 1
                self.log.append({
                    'timestamp': datetime.utcnow().isoformat(),
                    'email': to_email,
                    'subject': subject,
                    'status': 'sent'
                })
                print(f"✅ Sent to {to_email}")
                return True
            else:
                self.failed_count += 1
                self.log.append({
                    'timestamp': datetime.utcnow().isoformat(),
                    'email': to_email,
                    'subject': subject,
                    'status': f'failed_{response.status_code}'
                })
                print(f"❌ Failed {to_email}: {response.status_code}")
                return False

        except Exception as e:
            self.failed_count += 1
            print(f"❌ Error sending to {to_email}: {str(e)}")
            self.log.append({
                'timestamp': datetime.utcnow().isoformat(),
                'email': to_email,
                'subject': subject,
                'status': f'error: {str(e)}'
            })
            return False

    def send_batch(self, leads_csv, template_body, delay_seconds=1):
        """Send emails to batch of leads with rate limiting"""
        with open(leads_csv, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                email = row.get('email')
                name = row.get('name', 'Prospect')
                company = row.get('company', '')

                subject = f"Quick {company} audit — {name}"
                body = template_body.format(
                    name=name,
                    company=company
                )

                self.send_email(email, subject, body)
                time.sleep(delay_seconds)  # Rate limiting

    def summary(self):
        """Print summary"""
        total = self.sent_count + self.failed_count
        rate = (self.sent_count / total * 100) if total > 0 else 0
        print(f"\n{'='*50}")
        print(f"Phase 2 Email Summary:")
        print(f"  Sent: {self.sent_count}/{total} ({rate:.1f}%)")
        print(f"  Failed: {self.failed_count}")
        print(f"{'='*50}")

if __name__ == '__main__':
    # Example usage (customize for your leads/templates)
    sender = Phase2EmailSender()

    template = """Hi {name},

I noticed {company} has some performance opportunities that could improve conversions.

Would you be open to a quick 15-minute audit? I can show you exactly what's slowing you down.

Best,
[Your name]"""

    # sender.send_batch('DevAge/mergeproof_sales/leads_v1.csv', template)
    # sender.summary()
```

---

## Step 7: Validation Test (10 min)

### 7.1 Send Test Email to Yourself
```bash
python3 aican/email_sender_phase2.py send_test
```

**Verify:**
- [ ] Email arrives in inbox within 2 minutes
- [ ] Subject line matches
- [ ] Body text renders correctly
- [ ] From email shows as verified

### 7.2 Check Google Sheet Tracking
- [ ] Create test row in tracking sheet
- [ ] Update status manually to "Sent"
- [ ] Verify no errors

### 7.3 Checklist Before Production
- [ ] SendGrid account created ✅
- [ ] API key saved securely ✅
- [ ] Sender email verified ✅
- [ ] Python script tested ✅
- [ ] Test email received ✅
- [ ] Google Sheet tracking ready ✅

---

## Step 8: Ready for Phase 2

Once all checks pass:
1. Post to Team Bus: "Email infrastructure ready"
2. User begins warm leads sheet input
3. Tomorrow 9am: Send first batch of warm intros

---

## Emergency Troubleshooting

### Email Not Arriving
1. Check spam folder
2. Verify sender email in SendGrid dashboard
3. Check API key is correct: `echo $SENDGRID_API_KEY`
4. Try sending from SendGrid dashboard UI directly

### Rate Limiting Issues
1. SendGrid free tier: 100 emails/day
2. Script pauses 1 sec between emails
3. If hitting limit, increase delay_seconds to 2-3

### Python Import Errors
```bash
pip install --upgrade sendgrid
python3 -m pip install sendgrid
```

---

## References

- SendGrid Docs: https://docs.sendgrid.com/
- SendGrid Python Library: https://github.com/sendgrid/sendgrid-python
- API Key Management: https://app.sendgrid.com/settings/api_keys
- Sender Verification: https://app.sendgrid.com/settings/sender_auth

---

**Status:** Ready for implementation tomorrow morning
**Estimated Time:** 45 minutes total
**Owner:** CC2
**Critical Success Factor:** API key security (never commit to git, never share in Slack)

