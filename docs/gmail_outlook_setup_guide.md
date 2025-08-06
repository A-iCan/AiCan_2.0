# Email Automation Setup Guide

## Gmail Setup (theanhbach@gmail.com)

### Step 1: Enable 2-Factor Authentication
1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Enable 2-Step Verification if not already enabled

### Step 2: Generate App Password
1. Go to [App Passwords](https://myaccount.google.com/apppasswords)
2. Select "Mail" as the app
3. Generate password (16-character code like: `abcd efgh ijkl mnop`)
4. Copy this password for the setup script

## OHSU Outlook Setup (nguythe@ohsu.edu)

### Option 1: Regular Password
- Use your normal OHSU login password
- May require VPN connection to OHSU network

### Option 2: App Password (if 2FA enabled)
1. Log into [OHSU Office 365](https://office365.ohsu.edu)
2. Go to Security Settings → Additional Security Verification
3. Generate App Password for "Mail"
4. Use this instead of regular password

### Connection Settings
- **IMAP Server**: outlook.office365.com
- **IMAP Port**: 993 (SSL)
- **SMTP Server**: smtp.office365.com  
- **SMTP Port**: 587 (TLS)

## Troubleshooting

### Gmail Issues
- ❌ "Invalid credentials" → Use App Password, not regular password
- ❌ "Less secure apps" → App Passwords bypass this requirement
- ❌ "IMAP disabled" → Enable in Gmail Settings → Forwarding and POP/IMAP

### OHSU Outlook Issues
- ❌ "Login failed" → Check if VPN is required
- ❌ "Authentication failed" → Try App Password if 2FA is enabled
- ❌ "Connection timeout" → Verify OHSU network access
- ❌ "Account locked" → Contact OHSU IT Support

### Common Solutions
1. **VPN**: Connect to OHSU VPN before running automation
2. **Firewall**: Ensure ports 993 (IMAP) and 587 (SMTP) are open
3. **Antivirus**: Whitelist the Python email automation scripts
4. **Network**: Test from OHSU network first, then remote

## Running the Setup

```bash
# Run the automated setup
python3 /Users/nguythe/AiCan_2.0/automated_email_setup.py

# Test connections
python3 /Users/nguythe/AiCan_2.0/automated_email_processor.py --setup-test

# Start automation
./start_email_automation.sh
```

## Security Notes

- Credentials stored securely in macOS Keychain
- App Passwords are safer than regular passwords
- Scripts only draft responses, don't send automatically
- All drafts saved locally for review before sending