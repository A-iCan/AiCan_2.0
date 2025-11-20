#!/usr/bin/env python3
"""
Email Credential Validator - Pre-execution guard to prevent silent authentication failures
Detects credentials from multiple sources and validates before attempting sends
"""

import os
import json
from pathlib import Path
from typing import Dict, Tuple, List

class EmailCredentialValidator:
    """Validates email credentials before execution to prevent auth failures."""

    # Priority order for credential sources (highest to lowest)
    CREDENTIAL_SOURCES = [
        ("GMAIL_SMTP_PASSWORD", "environment", "Gmail app-specific password (16 chars)"),
        ("SENDGRID_API_KEY", "environment", "SendGrid API key"),
        ("MAILGUN_API_KEY", "environment", "Mailgun API key"),
        ("AWS_ACCESS_KEY_ID", "environment", "AWS SES credentials"),
        ("GOOGLE_APPLICATION_CREDENTIALS", "environment", "Google service account file"),
    ]

    def __init__(self):
        self.found_credentials = {}
        self.missing_credentials = []
        self.warnings = []

    def check_environment_variable(self, var_name: str, description: str) -> Tuple[bool, str]:
        """Check if environment variable exists and has value."""
        value = os.environ.get(var_name)
        if not value:
            self.missing_credentials.append(f"{var_name} ({description})")
            return False, None

        self.found_credentials[var_name] = {
            "value": value[:10] + "*" * (len(value) - 10) if len(value) > 10 else "***",
            "description": description,
            "source": "environment"
        }
        return True, value

    def check_credentials_file(self, file_path: str, description: str) -> Tuple[bool, str]:
        """Check if credentials file exists and is readable."""
        path = Path(file_path).expanduser()
        if not path.exists():
            self.missing_credentials.append(f"{file_path} ({description})")
            return False, None

        try:
            with open(path, 'r') as f:
                content = f.read()
            if not content.strip():
                self.warnings.append(f"Credentials file exists but is empty: {file_path}")
                return False, None

            # Try to parse as JSON if applicable
            try:
                json.loads(content)
                self.found_credentials[path.name] = {
                    "value": f"Valid JSON ({len(content)} bytes)",
                    "description": description,
                    "source": "file",
                    "path": str(path)
                }
            except json.JSONDecodeError:
                # Not JSON, but file exists
                self.found_credentials[path.name] = {
                    "value": f"Valid ({len(content)} bytes)",
                    "description": description,
                    "source": "file",
                    "path": str(path)
                }

            return True, str(path)
        except PermissionError:
            self.warnings.append(f"Permission denied reading credentials: {file_path}")
            return False, None
        except Exception as e:
            self.warnings.append(f"Error reading credentials file {file_path}: {e}")
            return False, None

    def validate_smtp_credentials(self) -> bool:
        """Validate SMTP-specific credentials."""
        smtp_password, _ = self.check_environment_variable(
            "GMAIL_SMTP_PASSWORD",
            "Gmail app-specific password (16-char code)"
        )
        return smtp_password

    def validate_gmail_oauth(self) -> bool:
        """Validate Gmail OAuth credentials."""
        oauth_file = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        if oauth_file:
            return self.check_credentials_file(oauth_file, "Google OAuth credentials")[0]

        # Check default locations
        default_locations = [
            "~/.credentials/google_oauth.json",
            "~/.credentials/mergeproof_oauth.json",
            "/Users/nguythe/Downloads/client_secret_*.json",
        ]

        for location in default_locations:
            if "*" in location:
                # Glob pattern
                from glob import glob
                matches = glob(os.path.expanduser(location))
                if matches:
                    return self.check_credentials_file(matches[0], "Google OAuth (auto-detected)")[0]
            else:
                if self.check_credentials_file(location, "Google OAuth (default location)")[0]:
                    return True

        return False

    def validate_sendgrid(self) -> bool:
        """Validate SendGrid credentials."""
        sendgrid_key, _ = self.check_environment_variable(
            "SENDGRID_API_KEY",
            "SendGrid API key (SG.xxxxx...)"
        )
        return sendgrid_key

    def validate_mailgun(self) -> bool:
        """Validate Mailgun credentials."""
        mailgun_key, _ = self.check_environment_variable(
            "MAILGUN_API_KEY",
            "Mailgun API key"
        )
        return mailgun_key

    def validate_aws_ses(self) -> bool:
        """Validate AWS SES credentials."""
        access_key, _ = self.check_environment_variable(
            "AWS_ACCESS_KEY_ID",
            "AWS access key"
        )
        secret_key, _ = self.check_environment_variable(
            "AWS_SECRET_ACCESS_KEY",
            "AWS secret key"
        )
        return access_key and secret_key

    def get_available_methods(self) -> List[str]:
        """Get list of available email sending methods."""
        methods = []

        if self.validate_smtp_credentials():
            methods.append("SMTP (Gmail)")
        if self.validate_gmail_oauth():
            methods.append("Gmail API")
        if self.validate_sendgrid():
            methods.append("SendGrid")
        if self.validate_mailgun():
            methods.append("Mailgun")
        if self.validate_aws_ses():
            methods.append("AWS SES")

        return methods

    def print_report(self) -> None:
        """Print validation report."""
        print("\n" + "="*70)
        print("🔐 EMAIL CREDENTIAL VALIDATION REPORT")
        print("="*70 + "\n")

        # Found credentials
        if self.found_credentials:
            print("✅ FOUND CREDENTIALS:")
            for cred_name, cred_info in self.found_credentials.items():
                print(f"  {cred_name}:")
                print(f"    Value: {cred_info['value']}")
                print(f"    Description: {cred_info['description']}")
                print(f"    Source: {cred_info['source']}")
                if cred_info['source'] == 'file' and 'path' in cred_info:
                    print(f"    Path: {cred_info['path']}")
            print()

        # Available methods
        methods = self.get_available_methods()
        if methods:
            print("✅ AVAILABLE EMAIL METHODS:")
            for method in methods:
                print(f"  • {method}")
            print()
        else:
            print("❌ NO EMAIL METHODS AVAILABLE")
            print()

        # Missing credentials
        if self.missing_credentials:
            print("⚠️  MISSING CREDENTIALS:")
            for missing in self.missing_credentials:
                print(f"  • {missing}")
            print()

        # Warnings
        if self.warnings:
            print("⚠️  WARNINGS:")
            for warning in self.warnings:
                print(f"  • {warning}")
            print()

        # Setup instructions
        if not methods:
            print("🔧 SETUP REQUIRED:")
            print("\nOption A: Gmail SMTP (Easiest)")
            print("  1. Go to: https://myaccount.google.com/apppasswords")
            print("  2. Generate app-specific password")
            print("  3. Export: export GMAIL_SMTP_PASSWORD='your-16-char-password'")
            print()
            print("Option B: SendGrid API")
            print("  1. Go to: https://app.sendgrid.com/settings/api_keys")
            print("  2. Create API key")
            print("  3. Export: export SENDGRID_API_KEY='SG.xxxxx...'")
            print()
            print("Option C: Google OAuth (Most Secure)")
            print("  1. Download credentials from Google Cloud Console")
            print("  2. Export: export GOOGLE_APPLICATION_CREDENTIALS='/path/to/creds.json'")
            print()

        print("="*70 + "\n")

    def is_ready_for_smtp(self) -> bool:
        """Check if system is ready for SMTP email send."""
        return bool(self.found_credentials) and bool(self.get_available_methods())


def main():
    """Run validation and display results."""
    validator = EmailCredentialValidator()
    validator.print_report()

    if validator.is_ready_for_smtp():
        print("✅ System is ready for email execution")
        return 0
    else:
        print("❌ System requires credential setup before email execution")
        return 1


if __name__ == "__main__":
    exit(main())
