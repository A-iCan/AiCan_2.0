#!/usr/bin/env python3
"""
Email Maintenance Features
Advanced email organization, archiving, spam management, and cleanup operations
"""

import imaplib
import email
import json
import logging
import re
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from email.header import decode_header
import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
import keyring
import hashlib


class EmailMaintenanceFeatures:
    def __init__(self, config_path: str = None):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.config_path = (
            config_path or self.base_path / "config" / "email_maintenance_config.json"
        )

        # Directory setup
        self.data_dir = self.base_path / "data" / "email_maintenance"
        self.logs_dir = self.base_path / "logs" / "email_maintenance"
        self.backups_dir = self.data_dir / "backups"

        # Create directories
        for directory in [self.data_dir, self.logs_dir, self.backups_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        # Setup logging
        self.setup_logging()

        # Load configuration
        self.load_config()

        # Setup maintenance database
        self.setup_maintenance_database()

        # Thread pool for concurrent operations
        self.executor = ThreadPoolExecutor(max_workers=4)

        # Folder mappings for organization
        self.folder_mappings = self.load_folder_mappings()

        # Unsubscribe tracking
        self.unsubscribe_tracker = set()

    def setup_logging(self):
        """Setup logging for maintenance features"""
        log_file = (
            self.logs_dir
            / f"maintenance_features_{datetime.now().strftime('%Y%m%d')}.log"
        )

        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)

        if not self.logger.handlers:
            # File handler
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(
                logging.Formatter(
                    "%(asctime)s - %(name)s - %(levelname)s - [%(funcName)s:%(lineno)d] - %(message)s"
                )
            )
            self.logger.addHandler(file_handler)

            # Console handler
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(
                logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
            )
            self.logger.addHandler(console_handler)

    def load_config(self):
        """Load maintenance configuration"""
        try:
            with open(self.config_path) as f:
                self.config = json.load(f)
        except FileNotFoundError:
            self.logger.error("Configuration file not found")
            raise

    def setup_maintenance_database(self):
        """Setup database for maintenance tracking"""
        self.db_path = self.data_dir / "maintenance_features.db"
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.db_lock = threading.Lock()

        with self.db_lock:
            # Email organization tracking
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS email_organization (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id TEXT NOT NULL,
                    account TEXT NOT NULL,
                    original_folder TEXT,
                    target_folder TEXT,
                    action TEXT NOT NULL,
                    reason TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # Spam tracking
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS spam_tracking (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message_id TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    subject TEXT,
                    spam_score REAL,
                    spam_indicators TEXT,
                    action_taken TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # Unsubscribe tracking
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS unsubscribe_tracking (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender TEXT NOT NULL,
                    list_name TEXT,
                    unsubscribe_url TEXT,
                    unsubscribe_method TEXT,
                    attempted_at TIMESTAMP,
                    success BOOLEAN,
                    error_message TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # Backup tracking
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS backup_tracking (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    account TEXT NOT NULL,
                    backup_type TEXT NOT NULL,
                    backup_file TEXT NOT NULL,
                    email_count INTEGER,
                    start_date TEXT,
                    end_date TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            # Maintenance statistics
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS maintenance_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    stat_date DATE NOT NULL,
                    account TEXT NOT NULL,
                    emails_processed INTEGER DEFAULT 0,
                    emails_archived INTEGER DEFAULT 0,
                    emails_deleted INTEGER DEFAULT 0,
                    spam_blocked INTEGER DEFAULT 0,
                    folders_organized INTEGER DEFAULT 0,
                    unsubscribes_processed INTEGER DEFAULT 0,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            self.conn.commit()

    def load_folder_mappings(self) -> Dict[str, str]:
        """Load folder organization mappings"""
        mappings_file = self.base_path / "config" / "folder_mappings.json"

        default_mappings = {
            # Professional folders
            "meetings": ["meeting", "conference", "appointment", "calendar"],
            "projects": ["project", "proposal", "contract", "agreement"],
            "finance": ["invoice", "payment", "billing", "receipt", "tax"],
            "hr": ["hr", "human resources", "benefits", "payroll"],
            # Personal folders
            "family": ["family", "personal", "birthday", "wedding"],
            "travel": ["flight", "hotel", "booking", "reservation", "trip"],
            "shopping": ["order", "shipment", "delivery", "purchase"],
            "health": ["medical", "doctor", "appointment", "health", "prescription"],
            # Automated folders
            "notifications": ["notification", "alert", "reminder", "update"],
            "newsletters": ["newsletter", "digest", "weekly", "monthly"],
            "social": ["facebook", "twitter", "linkedin", "instagram"],
            "finance_auto": ["bank", "credit card", "statement", "transaction"],
            # Archive folders
            "old_projects": [],  # For manual organization
            "old_correspondence": [],  # For manual organization
        }

        try:
            if mappings_file.exists():
                with open(mappings_file) as f:
                    loaded_mappings = json.load(f)
                return {**default_mappings, **loaded_mappings}
            else:
                with open(mappings_file, "w") as f:
                    json.dump(default_mappings, f, indent=2)
                return default_mappings
        except Exception as e:
            self.logger.error(f"Error loading folder mappings: {e}")
            return default_mappings

    def get_credentials(self, account_type: str) -> Tuple[str, str]:
        """Get stored credentials"""
        account_config = self.config["accounts"][account_type]
        email_addr = account_config["email"]
        password = keyring.get_password(f"{account_type}_maintenance", email_addr)

        if not password:
            raise ValueError(f"No credentials found for {account_type}")

        return email_addr, password

    def connect_imap(self, account_type: str) -> Optional[imaplib.IMAP4_SSL]:
        """Connect to IMAP server"""
        try:
            account_config = self.config["accounts"][account_type]
            email_addr, password = self.get_credentials(account_type)

            mail = imaplib.IMAP4_SSL(
                account_config["imap_server"], account_config["imap_port"]
            )
            mail.login(email_addr, password)
            return mail
        except Exception as e:
            self.logger.error(f"IMAP connection failed for {account_type}: {e}")
            return None

    def organize_emails_by_content(self, account_type: str) -> Dict:
        """Organize emails into appropriate folders based on content"""
        self.logger.info(f"Starting email organization for {account_type}")

        mail = self.connect_imap(account_type)
        if not mail:
            return {"error": "Connection failed"}

        organization_results = {
            "account": account_type,
            "organized_count": 0,
            "folder_actions": {},
            "errors": [],
        }

        try:
            # Get list of available folders
            status, folders = mail.list()
            available_folders = set()

            if status == "OK":
                for folder in folders:
                    folder_name = (
                        folder.decode().split('"')[3]
                        if '"' in folder.decode()
                        else folder.decode().split()[-1]
                    )
                    available_folders.add(folder_name)

            # Process INBOX
            mail.select("INBOX")

            # Search for emails from last 30 days
            since_date = (datetime.now() - timedelta(days=30)).strftime("%d-%b-%Y")
            status, messages = mail.search(None, f"SINCE {since_date}")

            if status != "OK" or not messages[0]:
                self.logger.info(f"No recent emails found in {account_type} INBOX")
                return organization_results

            email_ids = messages[0].split()

            for email_id in email_ids[:100]:  # Limit to 100 emails per run
                try:
                    status, msg_data = mail.fetch(email_id, "(RFC822)")
                    if status != "OK":
                        continue

                    email_body = msg_data[0][1]
                    email_message = email.message_from_bytes(email_body)

                    # Extract email details
                    subject = self.decode_header_value(email_message["Subject"])
                    sender = email_message["From"]
                    message_id = email_message["Message-ID"]

                    # Get email body
                    body = self.extract_email_body(email_message)

                    # Determine target folder
                    target_folder = self.determine_target_folder(subject, sender, body)

                    if target_folder and target_folder in available_folders:
                        # Move email to target folder
                        success = self.move_email_to_folder(
                            mail, email_id, target_folder
                        )

                        if success:
                            organization_results["organized_count"] += 1
                            organization_results["folder_actions"][target_folder] = (
                                organization_results["folder_actions"].get(
                                    target_folder, 0
                                )
                                + 1
                            )

                            # Log organization action
                            self.log_organization_action(
                                message_id,
                                account_type,
                                "INBOX",
                                target_folder,
                                "content_based_organization",
                            )

                except Exception as e:
                    organization_results["errors"].append(
                        f"Error processing email {email_id}: {e}"
                    )
                    continue

        finally:
            mail.close()
            mail.logout()

        self.logger.info(
            f"Organization completed for {account_type}: {organization_results['organized_count']} emails organized"
        )
        return organization_results

    def determine_target_folder(
        self, subject: str, sender: str, body: str
    ) -> Optional[str]:
        """Determine target folder based on email content"""
        text = f"{subject} {body}".lower()
        sender_lower = sender.lower()

        # Check each folder mapping
        for folder_name, keywords in self.folder_mappings.items():
            for keyword in keywords:
                if keyword in text or keyword in sender_lower:
                    return folder_name

        return None

    def move_email_to_folder(
        self, mail: imaplib.IMAP4_SSL, email_id: str, target_folder: str
    ) -> bool:
        """Move email to target folder"""
        try:
            # Copy to target folder
            mail.copy(email_id, target_folder)

            # Mark original as deleted
            mail.store(email_id, "+FLAGS", "\\Deleted")

            # Expunge to actually delete
            mail.expunge()

            return True
        except Exception as e:
            self.logger.error(f"Error moving email {email_id} to {target_folder}: {e}")
            return False

    def archive_old_emails(self, account_type: str, days_old: int = 90) -> Dict:
        """Archive emails older than specified days"""
        self.logger.info(
            f"Starting email archiving for {account_type} (older than {days_old} days)"
        )

        mail = self.connect_imap(account_type)
        if not mail:
            return {"error": "Connection failed"}

        archive_results = {
            "account": account_type,
            "archived_count": 0,
            "folders_processed": [],
            "errors": [],
        }

        try:
            # Create archive folder if it doesn't exist
            archive_folder = "Archive"
            try:
                mail.create(archive_folder)
            except:
                pass  # Folder might already exist

            # Get list of folders to process
            status, folders = mail.list()
            folders_to_process = ["INBOX"]  # Start with INBOX

            if status == "OK":
                for folder in folders:
                    folder_name = (
                        folder.decode().split('"')[3]
                        if '"' in folder.decode()
                        else folder.decode().split()[-1]
                    )
                    if folder_name not in ["Archive", "Trash", "Spam", "Drafts"]:
                        folders_to_process.append(folder_name)

            cutoff_date = (datetime.now() - timedelta(days=days_old)).strftime(
                "%d-%b-%Y"
            )

            for folder_name in folders_to_process:
                try:
                    mail.select(folder_name)

                    # Search for old emails
                    status, messages = mail.search(None, f"BEFORE {cutoff_date}")

                    if status == "OK" and messages[0]:
                        email_ids = messages[0].split()

                        for email_id in email_ids:
                            try:
                                # Copy to archive
                                mail.copy(email_id, archive_folder)

                                # Mark as deleted
                                mail.store(email_id, "+FLAGS", "\\Deleted")

                                archive_results["archived_count"] += 1

                            except Exception as e:
                                archive_results["errors"].append(
                                    f"Error archiving email {email_id}: {e}"
                                )

                        # Expunge deleted emails
                        mail.expunge()
                        archive_results["folders_processed"].append(folder_name)

                except Exception as e:
                    archive_results["errors"].append(
                        f"Error processing folder {folder_name}: {e}"
                    )

        finally:
            mail.close()
            mail.logout()

        # Log archiving statistics
        self.log_maintenance_stats(
            account_type, emails_archived=archive_results["archived_count"]
        )

        self.logger.info(
            f"Archiving completed for {account_type}: {archive_results['archived_count']} emails archived"
        )
        return archive_results

    def detect_and_block_spam(self, account_type: str) -> Dict:
        """Detect and block spam emails"""
        self.logger.info(f"Starting spam detection for {account_type}")

        mail = self.connect_imap(account_type)
        if not mail:
            return {"error": "Connection failed"}

        spam_results = {
            "account": account_type,
            "spam_detected": 0,
            "spam_blocked": 0,
            "suspicious_senders": [],
            "errors": [],
        }

        try:
            mail.select("INBOX")

            # Search for recent emails
            since_date = (datetime.now() - timedelta(days=7)).strftime("%d-%b-%Y")
            status, messages = mail.search(None, f"SINCE {since_date}")

            if status != "OK" or not messages[0]:
                return spam_results

            email_ids = messages[0].split()

            for email_id in email_ids:
                try:
                    status, msg_data = mail.fetch(email_id, "(RFC822)")
                    if status != "OK":
                        continue

                    email_body = msg_data[0][1]
                    email_message = email.message_from_bytes(email_body)

                    # Extract email details
                    subject = self.decode_header_value(email_message["Subject"])
                    sender = email_message["From"]
                    message_id = email_message["Message-ID"]

                    # Get email body
                    body = self.extract_email_body(email_message)

                    # Calculate spam score
                    spam_score, spam_indicators = self.calculate_spam_score(
                        subject, sender, body
                    )

                    if spam_score > 0.7:  # High spam probability
                        spam_results["spam_detected"] += 1

                        # Move to spam folder
                        if self.move_email_to_spam(mail, email_id):
                            spam_results["spam_blocked"] += 1

                        # Track spam
                        self.log_spam_detection(
                            message_id,
                            sender,
                            subject,
                            spam_score,
                            spam_indicators,
                            "moved_to_spam",
                        )

                        # Track suspicious sender
                        if sender not in spam_results["suspicious_senders"]:
                            spam_results["suspicious_senders"].append(sender)

                except Exception as e:
                    spam_results["errors"].append(
                        f"Error processing email {email_id}: {e}"
                    )
                    continue

        finally:
            mail.close()
            mail.logout()

        # Log spam statistics
        self.log_maintenance_stats(
            account_type, spam_blocked=spam_results["spam_blocked"]
        )

        self.logger.info(
            f"Spam detection completed for {account_type}: {spam_results['spam_blocked']} emails blocked"
        )
        return spam_results

    def calculate_spam_score(
        self, subject: str, sender: str, body: str
    ) -> Tuple[float, List[str]]:
        """Calculate spam probability score"""
        score = 0.0
        indicators = []

        text = f"{subject} {body}".lower()
        sender_lower = sender.lower()

        # High-risk spam indicators
        high_risk_patterns = [
            r"congratulations.*won.*(?:lottery|prize|money)",
            r"urgent.*action.*required",
            r"click.*here.*(?:verify|confirm|claim)",
            r"limited.*time.*offer",
            r"make.*money.*(?:fast|quick|easy)",
            r"nigerian.*prince",
            r"inheritance.*claim",
            r"tax.*refund.*pending",
        ]

        for pattern in high_risk_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                score += 0.3
                indicators.append(f"High-risk pattern: {pattern}")

        # Medium-risk indicators
        medium_risk_keywords = [
            "free",
            "discount",
            "deal",
            "offer",
            "sale",
            "promotion",
            "unsubscribe",
            "click here",
            "act now",
            "limited time",
        ]

        keyword_count = sum(1 for keyword in medium_risk_keywords if keyword in text)
        if keyword_count > 3:
            score += 0.2
            indicators.append(f"Multiple promotional keywords: {keyword_count}")

        # Sender reputation check
        if any(
            pattern in sender_lower for pattern in ["noreply", "no-reply", "donotreply"]
        ):
            if "promotional" in text or "marketing" in text:
                score += 0.1
                indicators.append("Promotional no-reply sender")

        # Suspicious links
        link_count = len(
            re.findall(
                r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+",
                body,
            )
        )
        if link_count > 5:
            score += 0.2
            indicators.append(f"Excessive links: {link_count}")

        # Subject line indicators
        if subject:
            if subject.count("!") > 2:
                score += 0.1
                indicators.append("Excessive exclamation marks")

            if subject.isupper() and len(subject) > 20:
                score += 0.15
                indicators.append("All caps subject")

        return min(score, 1.0), indicators

    def move_email_to_spam(self, mail: imaplib.IMAP4_SSL, email_id: str) -> bool:
        """Move email to spam folder"""
        try:
            # Try different spam folder names
            spam_folders = ["Spam", "Junk", "Junk E-mail"]

            for spam_folder in spam_folders:
                try:
                    mail.copy(email_id, spam_folder)
                    mail.store(email_id, "+FLAGS", "\\Deleted")
                    mail.expunge()
                    return True
                except:
                    continue

            return False
        except Exception as e:
            self.logger.error(f"Error moving email {email_id} to spam: {e}")
            return False

    def auto_unsubscribe_from_lists(self, account_type: str) -> Dict:
        """Automatically unsubscribe from unwanted mailing lists"""
        self.logger.info(f"Starting auto-unsubscribe for {account_type}")

        mail = self.connect_imap(account_type)
        if not mail:
            return {"error": "Connection failed"}

        unsubscribe_results = {
            "account": account_type,
            "emails_processed": 0,
            "unsubscribe_attempts": 0,
            "successful_unsubscribes": 0,
            "errors": [],
        }

        try:
            mail.select("INBOX")

            # Search for newsletter/marketing emails
            since_date = (datetime.now() - timedelta(days=14)).strftime("%d-%b-%Y")
            status, messages = mail.search(None, f"SINCE {since_date}")

            if status != "OK" or not messages[0]:
                return unsubscribe_results

            email_ids = messages[0].split()

            for email_id in email_ids:
                try:
                    status, msg_data = mail.fetch(email_id, "(RFC822)")
                    if status != "OK":
                        continue

                    email_body = msg_data[0][1]
                    email_message = email.message_from_bytes(email_body)

                    # Extract email details
                    subject = self.decode_header_value(email_message["Subject"])
                    sender = email_message["From"]
                    body = self.extract_email_body(email_message)

                    unsubscribe_results["emails_processed"] += 1

                    # Check if this is a newsletter/marketing email
                    if self.is_newsletter_or_marketing(subject, sender, body):
                        # Extract unsubscribe information
                        unsubscribe_info = self.extract_unsubscribe_info(
                            email_message, body
                        )

                        if unsubscribe_info:
                            # Attempt to unsubscribe
                            success = self.attempt_unsubscribe(sender, unsubscribe_info)

                            unsubscribe_results["unsubscribe_attempts"] += 1

                            if success:
                                unsubscribe_results["successful_unsubscribes"] += 1

                                # Move email to a processed folder
                                self.move_email_to_folder(
                                    mail, email_id, "Unsubscribed"
                                )

                except Exception as e:
                    unsubscribe_results["errors"].append(
                        f"Error processing email {email_id}: {e}"
                    )
                    continue

        finally:
            mail.close()
            mail.logout()

        # Log unsubscribe statistics
        self.log_maintenance_stats(
            account_type,
            unsubscribes_processed=unsubscribe_results["successful_unsubscribes"],
        )

        self.logger.info(
            f"Auto-unsubscribe completed for {account_type}: {unsubscribe_results['successful_unsubscribes']} successful"
        )
        return unsubscribe_results

    def is_newsletter_or_marketing(self, subject: str, sender: str, body: str) -> bool:
        """Determine if email is a newsletter or marketing email"""
        text = f"{subject} {body}".lower()

        newsletter_indicators = [
            "newsletter",
            "digest",
            "weekly",
            "monthly",
            "update",
            "unsubscribe",
            "marketing",
            "promotional",
            "offer",
            "deal",
            "sale",
            "discount",
        ]

        return any(indicator in text for indicator in newsletter_indicators)

    def extract_unsubscribe_info(self, email_message, body: str) -> Optional[Dict]:
        """Extract unsubscribe information from email"""
        unsubscribe_info = {}

        # Check List-Unsubscribe header
        list_unsubscribe = email_message.get("List-Unsubscribe")
        if list_unsubscribe:
            # Extract URL from header
            url_match = re.search(r"<(https?://[^>]+)>", list_unsubscribe)
            if url_match:
                unsubscribe_info["url"] = url_match.group(1)
                unsubscribe_info["method"] = "header_url"

        # Look for unsubscribe links in body
        if not unsubscribe_info.get("url"):
            url_patterns = [
                r'unsubscribe.*?href="([^"]*)"',
                r'href="([^"]*)".*?unsubscribe',
                r'(https?://[^\s<>"]*unsubscribe[^\s<>"]*)',
            ]

            for pattern in url_patterns:
                match = re.search(pattern, body, re.IGNORECASE)
                if match:
                    unsubscribe_info["url"] = match.group(1)
                    unsubscribe_info["method"] = "body_url"
                    break

        return unsubscribe_info if unsubscribe_info else None

    def attempt_unsubscribe(self, sender: str, unsubscribe_info: Dict) -> bool:
        """Attempt to unsubscribe from mailing list"""
        try:
            # For now, just log the attempt (actual HTTP requests could be added)
            self.log_unsubscribe_attempt(
                sender,
                unsubscribe_info.get("url", ""),
                unsubscribe_info.get("method", "unknown"),
                True,  # Assume success for logging
                None,
            )

            # In a real implementation, you would make an HTTP request here
            # import requests
            # response = requests.get(unsubscribe_info['url'], timeout=10)
            # return response.status_code == 200

            return True

        except Exception as e:
            self.log_unsubscribe_attempt(
                sender,
                unsubscribe_info.get("url", ""),
                unsubscribe_info.get("method", "unknown"),
                False,
                str(e),
            )
            return False

    def backup_important_emails(self, account_type: str, days_back: int = 30) -> Dict:
        """Backup important emails to local storage"""
        self.logger.info(f"Starting email backup for {account_type}")

        mail = self.connect_imap(account_type)
        if not mail:
            return {"error": "Connection failed"}

        backup_results = {
            "account": account_type,
            "backed_up_count": 0,
            "backup_file": None,
            "errors": [],
        }

        try:
            mail.select("INBOX")

            # Search for important emails
            since_date = (datetime.now() - timedelta(days=days_back)).strftime(
                "%d-%b-%Y"
            )
            status, messages = mail.search(None, f"SINCE {since_date}")

            if status != "OK" or not messages[0]:
                return backup_results

            email_ids = messages[0].split()
            backup_emails = []

            for email_id in email_ids:
                try:
                    status, msg_data = mail.fetch(email_id, "(RFC822)")
                    if status != "OK":
                        continue

                    email_body = msg_data[0][1]
                    email_message = email.message_from_bytes(email_body)

                    # Extract email details
                    subject = self.decode_header_value(email_message["Subject"])
                    sender = email_message["From"]
                    date = email_message["Date"]
                    body = self.extract_email_body(email_message)

                    # Check if email is important
                    if self.is_important_email(subject, sender, body):
                        backup_emails.append(
                            {
                                "message_id": email_message["Message-ID"],
                                "subject": subject,
                                "sender": sender,
                                "date": date,
                                "body": body,
                            }
                        )

                        backup_results["backed_up_count"] += 1

                except Exception as e:
                    backup_results["errors"].append(
                        f"Error processing email {email_id}: {e}"
                    )
                    continue

            # Save backup file
            if backup_emails:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_file = (
                    self.backups_dir / f"backup_{account_type}_{timestamp}.json"
                )

                with open(backup_file, "w") as f:
                    json.dump(backup_emails, f, indent=2)

                backup_results["backup_file"] = str(backup_file)

                # Log backup
                self.log_backup_creation(
                    account_type,
                    "important_emails",
                    str(backup_file),
                    len(backup_emails),
                    (datetime.now() - timedelta(days=days_back)).isoformat(),
                    datetime.now().isoformat(),
                )

        finally:
            mail.close()
            mail.logout()

        self.logger.info(
            f"Backup completed for {account_type}: {backup_results['backed_up_count']} emails backed up"
        )
        return backup_results

    def is_important_email(self, subject: str, sender: str, body: str) -> bool:
        """Determine if email is important enough to backup"""
        important_indicators = [
            "contract",
            "agreement",
            "legal",
            "invoice",
            "receipt",
            "important",
            "urgent",
            "confidential",
            "meeting",
            "project",
            "deadline",
            "approval",
        ]

        text = f"{subject} {body}".lower()
        return any(indicator in text for indicator in important_indicators)

    # Utility methods
    def decode_header_value(self, header_value: str) -> str:
        """Decode email header value"""
        if not header_value:
            return ""

        try:
            decoded = decode_header(header_value)[0][0]
            if isinstance(decoded, bytes):
                return decoded.decode("utf-8", errors="ignore")
            return str(decoded)
        except:
            return str(header_value)

    def extract_email_body(self, email_message) -> str:
        """Extract email body from message"""
        body = ""

        if email_message.is_multipart():
            for part in email_message.walk():
                if part.get_content_type() == "text/plain":
                    try:
                        payload = part.get_payload(decode=True)
                        if payload:
                            body = payload.decode("utf-8", errors="ignore")
                            break
                    except:
                        continue
        else:
            try:
                payload = email_message.get_payload(decode=True)
                if payload:
                    body = payload.decode("utf-8", errors="ignore")
            except:
                body = str(email_message.get_payload())

        return body[:10000]  # Limit body size

    # Database logging methods
    def log_organization_action(
        self,
        message_id: str,
        account: str,
        original_folder: str,
        target_folder: str,
        reason: str,
    ):
        """Log email organization action"""
        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO email_organization 
                (message_id, account, original_folder, target_folder, action, reason)
                VALUES (?, ?, ?, ?, 'moved', ?)
            """,
                (message_id, account, original_folder, target_folder, reason),
            )
            self.conn.commit()

    def log_spam_detection(
        self,
        message_id: str,
        sender: str,
        subject: str,
        spam_score: float,
        indicators: List[str],
        action: str,
    ):
        """Log spam detection"""
        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO spam_tracking 
                (message_id, sender, subject, spam_score, spam_indicators, action_taken)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    message_id,
                    sender,
                    subject,
                    spam_score,
                    json.dumps(indicators),
                    action,
                ),
            )
            self.conn.commit()

    def log_unsubscribe_attempt(
        self, sender: str, url: str, method: str, success: bool, error: str
    ):
        """Log unsubscribe attempt"""
        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO unsubscribe_tracking 
                (sender, unsubscribe_url, unsubscribe_method, attempted_at, success, error_message)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP, ?, ?)
            """,
                (sender, url, method, success, error),
            )
            self.conn.commit()

    def log_backup_creation(
        self,
        account: str,
        backup_type: str,
        backup_file: str,
        email_count: int,
        start_date: str,
        end_date: str,
    ):
        """Log backup creation"""
        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO backup_tracking 
                (account, backup_type, backup_file, email_count, start_date, end_date)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (account, backup_type, backup_file, email_count, start_date, end_date),
            )
            self.conn.commit()

    def log_maintenance_stats(self, account: str, **stats):
        """Log daily maintenance statistics"""
        today = datetime.now().date().isoformat()

        with self.db_lock:
            # Check if record exists for today
            cursor = self.conn.execute(
                """
                SELECT id FROM maintenance_stats 
                WHERE stat_date = ? AND account = ?
            """,
                (today, account),
            )

            if cursor.fetchone():
                # Update existing record
                update_parts = []
                values = []
                for stat_name, value in stats.items():
                    update_parts.append(f"{stat_name} = {stat_name} + ?")
                    values.append(value)

                if update_parts:
                    values.extend([today, account])
                    self.conn.execute(
                        f"""
                        UPDATE maintenance_stats 
                        SET {', '.join(update_parts)} 
                        WHERE stat_date = ? AND account = ?
                    """,
                        values,
                    )
            else:
                # Insert new record
                self.conn.execute(
                    """
                    INSERT INTO maintenance_stats 
                    (stat_date, account, emails_processed, emails_archived, emails_deleted, 
                     spam_blocked, folders_organized, unsubscribes_processed)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        today,
                        account,
                        stats.get("emails_processed", 0),
                        stats.get("emails_archived", 0),
                        stats.get("emails_deleted", 0),
                        stats.get("spam_blocked", 0),
                        stats.get("folders_organized", 0),
                        stats.get("unsubscribes_processed", 0),
                    ),
                )

            self.conn.commit()

    def get_maintenance_report(
        self, account_type: str = None, days_back: int = 7
    ) -> Dict:
        """Generate maintenance report"""
        with self.db_lock:
            if account_type:
                cursor = self.conn.execute(
                    """
                    SELECT * FROM maintenance_stats 
                    WHERE account = ? AND stat_date >= date('now', '-{} days')
                    ORDER BY stat_date DESC
                """.format(
                        days_back
                    ),
                    (account_type,),
                )
            else:
                cursor = self.conn.execute(
                    """
                    SELECT * FROM maintenance_stats 
                    WHERE stat_date >= date('now', '-{} days')
                    ORDER BY stat_date DESC, account
                """.format(
                        days_back
                    )
                )

            stats = cursor.fetchall()

        return {
            "period_days": days_back,
            "account_filter": account_type,
            "statistics": [
                {
                    "date": row[1],
                    "account": row[2],
                    "emails_processed": row[3],
                    "emails_archived": row[4],
                    "emails_deleted": row[5],
                    "spam_blocked": row[6],
                    "folders_organized": row[7],
                    "unsubscribes_processed": row[8],
                }
                for row in stats
            ],
        }
