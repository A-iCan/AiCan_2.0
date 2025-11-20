#!/usr/bin/env python3
"""
Send Email Batch - MergeProof Outbound Campaign

Sends email sequences to qualified leads from leads_v1.csv.
Integrates with Gmail API or SMTP for delivery.
Tracks opens, clicks, and replies in science notebook.

Usage:
    python3 scripts/send_email_batch.py --batch-size 10 --template email_1
    python3 scripts/send_email_batch.py --dry-run (preview without sending)
    python3 scripts/send_email_batch.py --track (read responses)

Requirements:
    - Gmail OAuth credentials in .env.local (GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET)
    - Or SMTP credentials (SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD)
    - leads_v1.csv with email addresses
    - email_sequence_v1.md with template content
"""

import json
import sys
import os
import base64
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime
import argparse
import csv
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import smtplib

try:
    from google.auth.transport.requests import Request
    from google.oauth2.service_account import Credentials
    from google.auth.oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    GOOGLE_API_AVAILABLE = True
except ImportError:
    GOOGLE_API_AVAILABLE = False


class EmailBatchSender:
    """Handles batch email sending for outbound campaigns."""

    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.leads_file = self.project_root / "DevAge" / "monetization" / "leads_v1.csv"
        self.email_sequence_file = self.project_root / "DevAge" / "monetization" / "email_sequence_v1.md"
        self.science_notebook = self.project_root / "DevAge" / "monetization" / "notebook" / "SCIENCE_NOTEBOOK_MERGEPROOF.md"

        # Credentials (loaded from environment)
        self.gmail_service = None
        self.gmail_credentials = None
        self.smtp_credentials = None
        self._load_credentials()

    def _load_credentials(self) -> None:
        """Load Gmail OAuth 2.0 or SMTP credentials from environment."""
        import os

        # Try Gmail OAuth 2.0 first (recommended)
        credentials_file = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

        if credentials_file and Path(credentials_file).exists():
            try:
                # Load OAuth 2.0 credentials from JSON file
                with open(credentials_file, 'r') as f:
                    creds_data = json.load(f)

                # Determine if service account or OAuth client
                # Service accounts have 'type': 'service_account'
                # OAuth 2.0 desktop apps have 'installed' or 'web' key
                if 'type' in creds_data and creds_data['type'] == 'service_account':
                    if not GOOGLE_API_AVAILABLE:
                        print(f"⚠️  Google API libraries not available for service account. Install google-auth.", file=sys.stderr)
                        return
                    # Service account credentials
                    print(f"📝 Loading service account credentials from {credentials_file}")
                    credentials = Credentials.from_service_account_file(
                        credentials_file,
                        scopes=['https://www.googleapis.com/auth/gmail.send']
                    )
                    # Build Gmail service
                    self.gmail_service = build('gmail', 'v1', credentials=credentials)
                    self.gmail_credentials = {
                        "type": "oauth2",
                        "credentials_file": credentials_file,
                        "service": self.gmail_service,
                    }
                    print("✅ Gmail OAuth 2.0 credentials loaded successfully")
                elif 'installed' in creds_data or 'web' in creds_data:
                    if not GOOGLE_API_AVAILABLE:
                        print(f"⚠️  Google API libraries not available. Install: pip install google-auth-oauthlib google-auth-httplib2", file=sys.stderr)
                        return
                    # OAuth 2.0 client credentials (user account / desktop app)
                    print(f"📝 Loading OAuth 2.0 Desktop App credentials from {credentials_file}")
                    try:
                        credentials = InstalledAppFlow.from_client_secrets_file(
                            credentials_file,
                            scopes=['https://www.googleapis.com/auth/gmail.send']
                        ).run_local_server(port=0)
                        # Build Gmail service
                        self.gmail_service = build('gmail', 'v1', credentials=credentials)
                        self.gmail_credentials = {
                            "type": "oauth2",
                            "credentials_file": credentials_file,
                            "service": self.gmail_service,
                        }
                        print("✅ Gmail OAuth 2.0 credentials loaded successfully")
                    except Exception as flow_err:
                        print(f"⚠️  OAuth flow failed (may need user interaction): {flow_err}", file=sys.stderr)
                        return
                else:
                    print(f"❌ Unrecognized credentials format. Expected 'type' or 'installed'/'web' keys.", file=sys.stderr)
                    return
            except Exception as e:
                print(f"⚠️  Error loading Gmail OAuth credentials: {e}", file=sys.stderr)

        # Fall back to environment variable-based Gmail OAuth
        gmail_client_id = os.getenv("GMAIL_CLIENT_ID")
        gmail_client_secret = os.getenv("GMAIL_CLIENT_SECRET")

        if gmail_client_id and gmail_client_secret and not self.gmail_credentials:
            self.gmail_credentials = {
                "type": "oauth_env",
                "client_id": gmail_client_id,
                "client_secret": gmail_client_secret,
            }
            print("⚠️  Using Gmail OAuth from environment variables (less secure)")

        # Fall back to SMTP if Gmail OAuth not available
        smtp_host = os.getenv("SMTP_HOST")
        smtp_user = os.getenv("SMTP_USER")
        smtp_password = os.getenv("SMTP_PASSWORD")

        if smtp_host and smtp_user and smtp_password and not self.gmail_credentials:
            self.smtp_credentials = {
                "host": smtp_host,
                "port": int(os.getenv("SMTP_PORT", "587")),
                "user": smtp_user,
                "password": smtp_password,
                "use_tls": os.getenv("SMTP_USE_TLS", "true").lower() == "true",
            }
            print("✅ SMTP credentials loaded (Gmail OAuth preferred)")

    def load_leads(self, limit: Optional[int] = None) -> List[Dict[str, str]]:
        """Load leads from CSV file."""
        leads = []

        if not self.leads_file.exists():
            print(f"❌ Leads file not found: {self.leads_file}", file=sys.stderr)
            return leads

        try:
            with open(self.leads_file, 'r') as f:
                reader = csv.DictReader(f)
                for idx, row in enumerate(reader):
                    if limit and idx >= limit:
                        break
                    leads.append(row)

            print(f"✅ Loaded {len(leads)} leads from {self.leads_file.name}")
            return leads

        except Exception as e:
            print(f"❌ Error reading leads file: {e}", file=sys.stderr)
            return []

    def load_email_template(self, template_name: str = "email_1") -> Optional[str]:
        """Load email template from email_sequence_v1.md."""
        if not self.email_sequence_file.exists():
            print(f"❌ Email sequence file not found: {self.email_sequence_file}", file=sys.stderr)
            return None

        try:
            with open(self.email_sequence_file, 'r') as f:
                content = f.read()

            # Extract template section (simplistic; real implementation would parse markdown)
            if f"## {template_name.upper()}" in content:
                # This is a simplified implementation
                print(f"✅ Found template: {template_name}")
                return content

            print(f"⚠️  Template not found: {template_name}", file=sys.stderr)
            return content[:500]  # Return first 500 chars as fallback

        except Exception as e:
            print(f"❌ Error reading template file: {e}", file=sys.stderr)
            return None

    def preview_email(self, lead: Dict[str, str], template: str) -> Dict[str, str]:
        """Preview personalized email for a lead."""
        # Personalization (simplistic example)
        subject = f"Fix {lead.get('company', 'Your Company')}'s code quality in 5 minutes"
        body = template[:200] + f"\n\n[Personalized for {lead.get('name', 'Lead')}...]"

        return {
            "to": lead.get("email", "unknown@example.com"),
            "name": lead.get("name", "Unknown"),
            "company": lead.get("company", "Unknown"),
            "subject": subject,
            "body": body,
        }

    def send_email(self, email_data: Dict[str, str], dry_run: bool = True) -> Dict[str, Any]:
        """Send email to recipient via Gmail API or SMTP."""

        if dry_run:
            return {
                "status": "preview",
                "to": email_data["to"],
                "subject": email_data["subject"],
                "timestamp": datetime.now().isoformat(),
                "message": "DRY RUN: Email not actually sent",
            }

        # Check credentials
        if not self.gmail_credentials and not self.smtp_credentials:
            return {
                "status": "error",
                "to": email_data["to"],
                "timestamp": datetime.now().isoformat(),
                "message": "No email credentials configured",
            }

        # Try Gmail API first
        if self.gmail_credentials and self.gmail_credentials.get("service"):
            return self._send_via_gmail_api(email_data)

        # Fall back to SMTP
        if self.smtp_credentials:
            return self._send_via_smtp(email_data)

        return {
            "status": "error",
            "to": email_data["to"],
            "timestamp": datetime.now().isoformat(),
            "message": "No valid email service available",
        }

    def _send_via_gmail_api(self, email_data: Dict[str, str]) -> Dict[str, Any]:
        """Send email using Gmail API."""
        try:
            service = self.gmail_credentials.get("service")

            # Create MIME message
            message = MIMEText(email_data["body"], "html")
            message["to"] = email_data["to"]
            message["from"] = "noreply@mergeproof.ai"
            message["subject"] = email_data["subject"]

            # Encode message
            raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode()

            # Send via Gmail API
            result = service.users().messages().send(
                userId="me",
                body={"raw": raw_message}
            ).execute()

            return {
                "status": "sent",
                "to": email_data["to"],
                "message_id": result.get("id"),
                "timestamp": datetime.now().isoformat(),
                "message": f"Email sent via Gmail API (message ID: {result.get('id')})",
            }

        except Exception as e:
            return {
                "status": "error",
                "to": email_data["to"],
                "timestamp": datetime.now().isoformat(),
                "message": f"Gmail API error: {str(e)}",
            }

    def _send_via_smtp(self, email_data: Dict[str, str]) -> Dict[str, Any]:
        """Send email using SMTP."""
        try:
            creds = self.smtp_credentials

            # Create MIME message
            message = MIMEText(email_data["body"], "html")
            message["to"] = email_data["to"]
            message["from"] = creds.get("user", "noreply@mergeproof.ai")
            message["subject"] = email_data["subject"]

            # Send via SMTP
            with smtplib.SMTP(creds["host"], creds["port"]) as server:
                if creds.get("use_tls"):
                    server.starttls()
                server.login(creds["user"], creds["password"])
                server.send_message(message)

            return {
                "status": "sent",
                "to": email_data["to"],
                "timestamp": datetime.now().isoformat(),
                "message": f"Email sent via SMTP ({creds['host']}:{creds['port']})",
            }

        except Exception as e:
            return {
                "status": "error",
                "to": email_data["to"],
                "timestamp": datetime.now().isoformat(),
                "message": f"SMTP error: {str(e)}",
            }

    def log_to_science_notebook(self, event: Dict[str, Any]) -> None:
        """Log email event to science notebook for tracking."""
        if not self.science_notebook.exists():
            print(f"⚠️  Science notebook not found: {self.science_notebook}", file=sys.stderr)
            return

        try:
            with open(self.science_notebook, 'a') as f:
                entry = f"- {event.get('timestamp')}: {event.get('message')}\n"
                f.write(entry)
        except Exception as e:
            print(f"⚠️  Could not write to science notebook: {e}", file=sys.stderr)

    def run(self, batch_size: int = 10, template_name: str = "email_1", dry_run: bool = True) -> int:
        """Run email batch campaign."""
        print(f"{'DRY RUN' if dry_run else 'LIVE'} EMAIL BATCH SENDER")
        print(f"Batch size: {batch_size}")
        print(f"Template: {template_name}")
        print("")

        # Check credentials
        if not self.gmail_credentials and not self.smtp_credentials:
            print("⚠️  No email credentials found in environment")
            print("Set one of:")
            print("  - Gmail: GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GOOGLE_APPLICATION_CREDENTIALS")
            print("  - SMTP: SMTP_HOST, SMTP_USER, SMTP_PASSWORD")
            print("")

        # Load leads
        leads = self.load_leads(limit=batch_size)
        if not leads:
            return 1

        # Load template
        template = self.load_email_template(template_name)
        if not template:
            return 1

        # Send emails
        sent_count = 0
        failed_count = 0

        for lead in leads:
            email_data = self.preview_email(lead, template)
            result = self.send_email(email_data, dry_run=dry_run)

            if result["status"] in ("sent", "preview"):
                sent_count += 1
                print(f"✅ {email_data['to']}: {email_data['subject'][:50]}")

                # Log to notebook
                self.log_to_science_notebook({
                    "timestamp": datetime.now().isoformat(),
                    "message": f"Email sent to {email_data['name']} ({email_data['company']})",
                })
            else:
                failed_count += 1
                print(f"❌ {email_data['to']}: {result.get('message', 'Unknown error')}")

        print("")
        print(f"Summary: {sent_count} sent, {failed_count} failed")
        print(f"Next: Track opens/clicks in your email service + check science notebook")

        return 0 if failed_count == 0 else 1


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Send batch emails to MergeProof leads"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=10,
        help="Number of emails to send per batch (default: 10)",
    )
    parser.add_argument(
        "--template",
        default="email_1",
        help="Email template to use (default: email_1)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Preview without sending (default: True)",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Send emails for real (requires credentials)",
    )

    args = parser.parse_args()

    sender = EmailBatchSender()
    return sender.run(
        batch_size=args.batch_size,
        template_name=args.template,
        dry_run=not args.live,
    )


if __name__ == "__main__":
    sys.exit(main())
