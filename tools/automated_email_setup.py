#!/usr/bin/env python3
"""
Automated Email Response System Setup
Handles secure credential storage and automated email processing
"""

import keyring
import getpass
import json
import os
from pathlib import Path

class AutomatedEmailSetup:
    def __init__(self):
        self.config_path = Path("/Users/nguythe/AiCan_2.0/config/email_automation.json")
        self.config_path.parent.mkdir(exist_ok=True)
        
    def setup_gmail_credentials(self):
        """Setup Gmail with App Password for automation"""
        print("Gmail Setup - You need an App Password for automation")
        print("1. Go to Google Account Settings → Security → 2-Step Verification")
        print("2. Generate App Password for 'Mail'")
        print("3. Use the 16-character app password below")
        
        email = input("Gmail address (theanhbach@gmail.com): ") or "theanhbach@gmail.com"
        app_password = getpass.getpass("Gmail App Password (16 chars): ")
        
        # Store securely in keyring
        keyring.set_password("gmail_automation", email, app_password)
        print("✅ Gmail credentials stored securely")
        return email
        
    def setup_ohsu_credentials(self):
        """Setup OHSU Outlook email credentials"""
        print("\nOHSU Outlook Email Setup")
        print("Note: OHSU uses Outlook/Exchange. You may need:")
        print("1. Your regular OHSU password")
        print("2. Or an App Password if 2FA is enabled")
        print("3. VPN connection may be required")
        
        email = input("OHSU email (nguythe@ohsu.edu): ") or "nguythe@ohsu.edu"
        password = getpass.getpass("OHSU/Outlook Password: ")
        
        # Store securely in keyring
        keyring.set_password("ohsu_automation", email, password)
        print("✅ OHSU Outlook credentials stored securely")
        return email
        
    def create_automation_config(self, gmail_email, ohsu_email):
        """Create automation configuration"""
        config = {
            "accounts": {
                "gmail": {
                    "email": gmail_email,
                    "imap_server": "imap.gmail.com",
                    "imap_port": 993,
                    "smtp_server": "smtp.gmail.com",
                    "smtp_port": 587
                },
                "ohsu": {
                    "email": ohsu_email,
                    "imap_server": "outlook.office365.com",
                    "imap_port": 993,
                    "smtp_server": "smtp.office365.com",
                    "smtp_port": 587
                }
            },
            "automation": {
                "check_interval_minutes": 15,
                "auto_draft_responses": True,
                "require_approval_before_sending": True,
                "priority_keywords": ["urgent", "asap", "deadline", "meeting"],
                "skip_folders": ["spam", "trash", "drafts"],
                "max_emails_per_run": 50
            },
            "ai_settings": {
                "response_tone": "professional",
                "include_context": True,
                "max_response_length": 500,
                "auto_categorize": True
            }
        }
        
        with open(self.config_path, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"✅ Configuration saved to {self.config_path}")
        
    def run_setup(self):
        """Run complete setup process"""
        print("🚀 Setting up Automated Email Response System")
        print("=" * 50)
        
        gmail_email = self.setup_gmail_credentials()
        ohsu_email = self.setup_ohsu_credentials()
        self.create_automation_config(gmail_email, ohsu_email)
        
        print("\n✅ Setup Complete!")
        print("Next steps:")
        print("1. Run: python automated_email_processor.py --setup-test")
        print("2. Run: python automated_email_processor.py --start-automation")

if __name__ == "__main__":
    setup = AutomatedEmailSetup()
    setup.run_setup()