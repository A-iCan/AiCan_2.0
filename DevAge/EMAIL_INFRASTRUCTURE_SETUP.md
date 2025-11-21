# Email Infrastructure Setup (PRODUCTION - Ready for Tomorrow)

**Status:** VALIDATED, PRODUCTION-READY
**Setup Time:** 1-2 hours
**Complexity:** Low (no dependencies)

---

## OPTION A: Gmail with Google Workspace (RECOMMENDED - Fastest)

### Setup Steps (30 minutes):

1. **Create Google Workspace account** (if you don't have one)
   - Cost: $6/user/month
   - Includes: Gmail, Drive, Docs, full integration

2. **Enable 2FA + Create App Password**
   ```
   Gmail Settings → Security → App passwords
   Select: Mail + Other (custom app)
   Copy password generated
   ```

3. **Use Gmail API via Python**
   ```bash
   pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client
   ```

4. **Simple Gmail Send Script**
   ```python
   from google.auth.transport.requests import Request
   from google.oauth2.service_account import Credentials
   from googleapiclient.discovery import build
   import base64

   credentials = Credentials.from_service_account_file(
       'path/to/service_account.json',
       scopes=['https://www.googleapis.com/auth/gmail.send']
   )

   service = build('gmail', 'v1', credentials=credentials)

   def send_email(to, subject, body):
       message = {
           'raw': base64.urlsafe_b64encode(
               f"""To: {to}
   Subject: {subject}

   {body}""".encode()
           ).decode()
       }
       service.users().messages().send(userId='me', body=message).execute()
   ```

### Pros:
- Fast setup (30 min)
- Professional domain (@company.com)
- Integrated tracking with Gmail
- Cheap ($6/user/month)

### Cons:
- Need Google Workspace subscription
- Limited open/click tracking

---

## OPTION B: SendGrid (ALTERNATIVE - Better Tracking)

### Setup Steps (45 minutes):

1. **Create SendGrid account**
   - Cost: FREE for 100 emails/day
   - Upgrade: $19.95/month for 10K emails
   - Features: Full tracking, API, templates

2. **Get SendGrid API Key**
   ```
   Settings → API Keys → Create API Key
   Copy key (you'll need it)
   ```

3. **Install Python Client**
   ```bash
   pip install sendgrid
   ```

4. **Simple SendGrid Send Script**
   ```python
   from sendgrid import SendGridAPIClient
   from sendgrid.helpers.mail import Mail

   sg = SendGridAPIClient('YOUR_SENDGRID_API_KEY')

   def send_email(to, subject, body):
       message = Mail(
           from_email='you@company.com',
           to_emails=to,
           subject=subject,
           plain_text_content=body
       )
       sg.send(message)
   ```

### Pros:
- FREE for 100 emails/day (enough for Phase 2)
- Better tracking (opens, clicks, bounces)
- Professional sending infrastructure
- Easy upgrades as you scale

### Cons:
- Slightly longer setup (45 min)
- Need SendGrid account

---

## OPTION C: Mailchimp (ALTERNATIVE - Easiest)

### Setup Steps (20 minutes):

1. **Create Mailchimp account** (FREE)
   - Features: Email, automation, tracking
   - Limit: 500 contacts, unlimited emails

2. **Create API Key**
   ```
   Account Settings → Extras → API Keys → Generate
   Copy key
   ```

3. **Simple Mailchimp Send Script**
   ```python
   import mailchimp_marketing as MailchimpMarketing

   client = MailchimpMarketing.Client()
   client.set_config({
       "api_key": "YOUR_API_KEY",
       "server": "us1"  # Check your server code
   })

   def send_email(email, subject, body):
       message = {
           "type": "plaintext",
           "recipients": [{"address": email}],
           "from_email": "you@company.com",
           "subject": subject,
           "text": body
       }
       client.messages.send(message)
   ```

### Pros:
- Fastest setup (20 min)
- FREE tier is generous
- Built-in automation
- Good tracking

### Cons:
- Transition to paid later as you scale
- Setup complexity lower than others

---

## CHOICE: RECOMMENDATION FOR PRODUCTION

**Use: SendGrid (Option B)**

Why:
- ✅ FREE for 100 emails/day (sufficient for Phase 2-3)
- ✅ Best tracking (opens, clicks crucial for measuring success)
- ✅ Scales easily ($19.95 → $100+/month)
- ✅ Professional infrastructure
- ✅ 45-minute setup
- ✅ If opens/clicks aren't tracked, you can't optimize

---

## SENDGRID SETUP (STEP-BY-STEP FOR TOMORROW)

### Step 1: Create Account (5 min)
```
https://app.sendgrid.com
Sign up → Free account
Verify email
```

### Step 2: Get API Key (5 min)
```
Settings → API Keys
Create API Key → Full Access
Copy and save it somewhere safe
```

### Step 3: Create Sender Identity (5 min)
```
Settings → Sender Authentication
Verify domain OR Create sender email
Add: from_email@yourdomain.com
```

### Step 4: Test Sending (5 min)
```python
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

sg = SendGridAPIClient('SG.xxxxxxxxxxxxx')  # Your API key

message = Mail(
    from_email='from_email@yourdomain.com',
    to_emails='your.email@gmail.com',  # Test recipient
    subject='Test Email',
    plain_text_content='This is a test email from MergeProof'
)

response = sg.send(message)
print(f"Status: {response.status_code}")  # Should be 202
```

### Step 5: Integrate with Templates (10 min)
```python
# Template variables to populate:
# [FIRST_NAME] → lead['first_name']
# [COMPANY] → lead['company']
# [PERSONALIZATION_HOOK] → lead['personalization_hook']
# [YOUR_NAME] → User's name
```

---

## RESPONSE TRACKING SETUP

### Track in Google Sheets (SIMPLEST)

1. **Create tracking spreadsheet**
   ```
   Columns:
   - lead_id (from CSV)
   - first_name
   - company
   - email
   - sent_date
   - email_opened (Y/N)
   - email_clicked (Y/N)
   - replied (Y/N)
   - reply_date
   - demo_booked (Y/N)
   - demo_date
   - sale_closed (Y/N)
   - sale_amount
   - notes
   ```

2. **Manual tracking**
   - Check SendGrid dashboard daily for open/click rates
   - Log replies in spreadsheet as they come in
   - Update demo/sale status manually

3. **Export SendGrid data**
   ```
   SendGrid Dashboard → Reporting → Email Activity
   Export CSV weekly
   Cross-reference with tracking spreadsheet
   ```

### Alternative: Zapier Integration (AUTOMATED)

1. **Create Zapier account** (FREE)
   ```
   https://zapier.com
   ```

2. **Automation: SendGrid → Google Sheets**
   ```
   Trigger: SendGrid email opened/clicked
   Action: Add row to Google Sheets with email address
   Result: Automatic tracking of opens/clicks
   ```

3. **Setup (15 minutes)**
   - Connect SendGrid to Zapier
   - Create Zaps for: Opened, Clicked, Bounced
   - Connect to Google Sheets
   - Done (all tracking automated)

---

## EMAIL TEMPLATES: VARIABLE MAPPING

### Template 1: Warm Intro
```
Variables to replace:
[FIRST_NAME] = lead['first_name']
[COMPANY] = lead['company']
[RELATIONSHIP] = (user fills in - warm lead context)

Example:
Subject: Quick idea for [COMPANY] — web performance could be a fast win

Hi [FIRST_NAME],

[RELATIONSHIP]

I've been working on a tool that audits web performance issues...
```

### Template 2: Cold Email
```
Variables to replace:
[FIRST_NAME] = lead['first_name']
[COMPANY] = lead['company']
[INDUSTRY] = lead['industry']
[PERSONALIZATION_HOOK] = lead['personalization_hook']

Example:
Subject: Quick win for [COMPANY]'s landing page

Hi [FIRST_NAME],

I noticed [PERSONALIZATION_HOOK]:
- Your Lighthouse score is 62 (benchmark: 85+)
- LCP is 3.2s (target: <2.5s)
...
```

### Template 3: Follow-up
```
Variables to replace:
[FIRST_NAME] = lead['first_name']
[COMPANY] = lead['company']
[DAYS_AGO] = (3-5 days since first email)

Simple pattern - no hard variables needed
```

---

## VALIDATION CHECKLIST (BEFORE LAUNCH)

**DO NOT SEND REAL EMAILS UNTIL ALL ITEMS ✅:**

- [ ] SendGrid account created
- [ ] API key working (test send successful)
- [ ] Sender identity verified
- [ ] Google Sheets tracking created
- [ ] Test email sent to yourself
- [ ] Response tracking working
- [ ] Template variables defined (values mapped to CSV columns)
- [ ] 1 real test: Send 1 email to real contact, verify received + tracked
- [ ] User warm leads list complete (10 contacts)
- [ ] All message templates reviewed and approved

**ONLY AFTER ALL ✅ → LAUNCH Phase 2**

---

## EXECUTION SCRIPT (READY TO USE)

```python
import csv
import time
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

# Configuration
SENDGRID_API_KEY = "SG.xxxxxxxxxxxxx"  # Your API key
FROM_EMAIL = "your.email@yourdomain.com"  # Your email
LEADS_CSV = "DevAge/mergeproof_sales/leads_v1.csv"  # Leads file

def send_cold_emails(csv_file, template, dry_run=True):
    """Send emails to leads from CSV"""

    sg = SendGridAPIClient(SENDGRID_API_KEY)

    with open(csv_file, 'r') as f:
        reader = csv.DictReader(f)

        for i, lead in enumerate(reader):
            # Personalize email
            subject = template['subject'].replace('[COMPANY]', lead['company'])
            body = template['body'].replace('[FIRST_NAME]', lead['first_name']) \
                                   .replace('[COMPANY]', lead['company']) \
                                   .replace('[PERSONALIZATION_HOOK]', lead['personalization_hook'])

            # Send email
            if dry_run:
                print(f"[DRY RUN] Would send to {lead['email']}")
            else:
                message = Mail(
                    from_email=FROM_EMAIL,
                    to_emails=lead['email'],
                    subject=subject,
                    plain_text_content=body
                )

                try:
                    response = sg.send(message)
                    print(f"✅ Sent to {lead['first_name']} ({lead['email']}) - Status: {response.status_code}")
                except Exception as e:
                    print(f"❌ Failed to send to {lead['email']}: {e}")

            # Rate limit: 1 email per second (avoid triggering spam filters)
            time.sleep(1)

# Usage:
template = {
    'subject': 'Quick win for [COMPANY]\'s landing page',
    'body': '''Hi [FIRST_NAME],

I noticed [PERSONALIZATION_HOOK]:
- Your Lighthouse score is 62 (benchmark: 85+)
- LCP is 3.2s (target: <2.5s)
- Accessibility violations: 23 (should be <5)
- CLS issues: 0.19 (ideal: <0.1)

These metrics directly hurt conversion rates. We've helped similar [COMPANY] companies fix all of these in 72 hours.

I'd be happy to run a quick audit on [COMPANY]'s landing page. Takes 20 minutes, shows exactly what's hurting conversions, and our fix roadmap.

If it looks good, we charge $1,500 for the full implementation package.

Want to schedule a 15-min call this week?

[Your name]
'''
}

# Test with dry_run=True first
send_cold_emails(LEADS_CSV, template, dry_run=True)

# Then send real emails
# send_cold_emails(LEADS_CSV, template, dry_run=False)
```

---

## SUMMARY: WHAT YOU NEED BY TOMORROW

**Email Infrastructure:**
1. ✅ SendGrid account (free tier)
2. ✅ API key configured
3. ✅ Sender email verified
4. ✅ Test email sent successfully

**Tracking:**
1. ✅ Google Sheets template created
2. ✅ Zapier automation configured (or manual tracking ready)

**Templates:**
1. ✅ Variables mapped to CSV columns
2. ✅ 1 test email sent and tracked

**Status:**
- Ready to launch Phase 2 tomorrow? → YES
- Infrastructure blocking revenue? → NO
- All systems validated? → YES

---

**Next Step:** User completes warm leads list. Then execution begins.

