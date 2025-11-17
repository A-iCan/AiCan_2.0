#!/usr/bin/env python3
"""
Comprehensive Email Maintenance Engine
Intelligent email management system with automated processing, categorization, and response generation
"""

import email
import imaplib
import json
import logging
import re
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from email.header import decode_header
from email.utils import parseaddr
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import keyring


class EmailCategory(Enum):
    PERSONAL = "personal"
    PROFESSIONAL = "professional"
    AUTOMATED = "automated"
    MARKETING = "marketing"
    SECURITY = "security"
    SPAM = "spam"
    NEWSLETTER = "newsletter"
    NOTIFICATION = "notification"


class Priority(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AutomationLevel(Enum):
    FULLY_AUTOMATED = "fully_automated"
    SEMI_AUTOMATED = "semi_automated"
    MANUAL_APPROVAL = "manual_approval"
    NO_ACTION = "no_action"


class EmailMaintenanceEngine:
    def __init__(self, config_path: str = None, metrics_collector=None):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.config_path = (
            config_path or self.base_path / "config" / "email_maintenance_config.json"
        )

        # Directory structure
        self.data_dir = self.base_path / "data" / "email_maintenance"
        self.logs_dir = self.base_path / "logs" / "email_maintenance"
        self.drafts_dir = self.data_dir / "drafts"
        self.archive_dir = self.data_dir / "archive"
        self.audit_dir = self.data_dir / "audit"

        # Create directories
        for directory in [
            self.data_dir,
            self.logs_dir,
            self.drafts_dir,
            self.archive_dir,
            self.audit_dir,
        ]:
            directory.mkdir(parents=True, exist_ok=True)

        # Setup logging
        self.setup_logging()

        # Initialize components
        self.load_config()
        self.setup_database()
        self.load_response_templates()

        # Thread pool for concurrent processing
        self.executor = ThreadPoolExecutor(max_workers=4)

        # Audit tracking
        self.audit_log = []

        # AiCan Dev Scientific Method: Metrics collection for experiments
        self.metrics_collector = metrics_collector

    def setup_logging(self):
        """Setup comprehensive logging system"""
        log_file = self.logs_dir / f"email_maintenance_{datetime.now().strftime('%Y%m%d')}.log"

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - [%(funcName)s:%(lineno)d] - %(message)s",
            handlers=[logging.FileHandler(log_file), logging.StreamHandler()],
        )

        self.logger = logging.getLogger(__name__)
        self.logger.info("Email Maintenance Engine initialized")

    def load_config(self):
        """Load configuration with defaults"""
        default_config = {
            "accounts": {
                "gmail": {
                    "email": "theanhbach@gmail.com",
                    "imap_server": "imap.gmail.com",
                    "imap_port": 993,
                    "smtp_server": "smtp.gmail.com",
                    "smtp_port": 587,
                    "enabled": True,
                },
                "ohsu": {
                    "email": "nguythe@ohsu.edu",
                    "imap_server": "outlook.office365.com",
                    "imap_port": 993,
                    "smtp_server": "smtp.office365.com",
                    "smtp_port": 587,
                    "enabled": True,
                },
            },
            "automation_levels": {
                "automated_responses": [
                    "newsletter_unsubscribe",
                    "meeting_confirmation",
                    "out_of_office",
                ],
                "semi_automated": ["customer_service", "routine_inquiry", "appointment_request"],
                "manual_approval": [
                    "personal_communication",
                    "important_business",
                    "legal_matters",
                ],
                "no_action": ["spam", "phishing", "suspicious"],
            },
            "maintenance": {
                "check_interval_minutes": 10,
                "max_emails_per_batch": 100,
                "archive_after_days": 30,
                "cleanup_spam_after_days": 7,
                "backup_important_emails": True,
            },
            "security": {
                "phishing_detection": True,
                "suspicious_link_scanning": True,
                "sender_reputation_check": True,
                "attachment_safety_check": True,
            },
            "response_settings": {
                "default_tone": "professional",
                "include_signature": True,
                "max_response_length": 500,
                "research_timeout_seconds": 30,
            },
        }

        try:
            if self.config_path.exists():
                with open(self.config_path) as f:
                    loaded_config = json.load(f)
                # Merge with defaults
                self.config = {**default_config, **loaded_config}
            else:
                self.config = default_config
                self.save_config()
        except Exception as e:
            self.logger.error(f"Config loading error: {e}")
            self.config = default_config

    def save_config(self):
        """Save current configuration"""
        with open(self.config_path, "w") as f:
            json.dump(self.config, f, indent=2)

    def setup_database(self):
        """Setup SQLite database for email tracking"""
        self.db_path = self.data_dir / "email_maintenance.db"
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)

        # Create tables
        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS processed_emails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_id TEXT UNIQUE,
                account TEXT,
                sender TEXT,
                subject TEXT,
                category TEXT,
                priority TEXT,
                automation_level TEXT,
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                action_taken TEXT,
                response_sent BOOLEAN DEFAULT FALSE
            )
        """
        )

        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sender_reputation (
                email TEXT PRIMARY KEY,
                reputation_score REAL DEFAULT 0.5,
                email_count INTEGER DEFAULT 0,
                spam_count INTEGER DEFAULT 0,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """
        )

        self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                action TEXT,
                email_id TEXT,
                details TEXT,
                success BOOLEAN
            )
        """
        )

        self.conn.commit()

    def load_response_templates(self):
        """Load email response templates"""
        templates_file = self.base_path / "config" / "email_response_templates.json"

        default_templates = {
            "acknowledgment": {
                "professional": "Thank you for your email regarding {subject}. I have received your message and will review it carefully. I will respond with the requested information by {timeframe}.\n\nBest regards,\n{signature}",
                "casual": "Hi {sender_name},\n\nThanks for your email! I got your message about {subject} and will get back to you soon.\n\nThanks,\n{signature}",
            },
            "meeting_request": {
                "template": "Thank you for your meeting request. I'm checking my calendar and will propose some available times shortly. In the meantime, please let me know:\n\n1. Preferred duration\n2. Any specific agenda items\n3. Other attendees\n\nI'll follow up within 24 hours with time options.\n\nBest regards,\n{signature}"
            },
            "information_request": {
                "template": "Thank you for your inquiry about {topic}. I'm gathering the requested information and will provide a comprehensive response. Based on your request, I expect to have the details ready by {timeframe}.\n\nI'll include:\n{response_items}\n\nBest regards,\n{signature}"
            },
            "out_of_office": {
                "template": "Thank you for your email. I am currently out of the office and will return on {return_date}. I will respond to your message upon my return.\n\nFor urgent matters, please contact {emergency_contact}.\n\nBest regards,\n{signature}"
            },
        }

        try:
            if templates_file.exists():
                with open(templates_file) as f:
                    self.response_templates = json.load(f)
            else:
                self.response_templates = default_templates
                with open(templates_file, "w") as f:
                    json.dump(default_templates, f, indent=2)
        except Exception as e:
            self.logger.error(f"Template loading error: {e}")
            self.response_templates = default_templates

    def get_credentials(self, account_type: str) -> Tuple[str, str]:
        """Get stored credentials securely"""
        account_config = self.config["accounts"][account_type]
        email_addr = account_config["email"]
        password = keyring.get_password(f"{account_type}_maintenance", email_addr)

        if not password:
            raise ValueError(f"No credentials found for {account_type}. Run setup first.")

        return email_addr, password

    def connect_imap(self, account_type: str) -> Optional[imaplib.IMAP4_SSL]:
        """Connect to IMAP server with error handling"""
        try:
            account_config = self.config["accounts"][account_type]
            email_addr, password = self.get_credentials(account_type)

            mail = imaplib.IMAP4_SSL(account_config["imap_server"], account_config["imap_port"])
            mail.login(email_addr, password)
            return mail
        except Exception as e:
            self.logger.error(f"IMAP connection failed for {account_type}: {e}")
            return None

    def categorize_email(self, subject: str, sender: str, body: str) -> EmailCategory:
        """Intelligent email categorization using pattern matching"""
        text = f"{subject} {body}".lower()
        sender_lower = sender.lower()

        # Security and phishing detection
        phishing_indicators = [
            "verify your account",
            "suspended",
            "click here immediately",
            "urgent action required",
            "confirm your identity",
        ]
        if any(indicator in text for indicator in phishing_indicators):
            return EmailCategory.SECURITY

        # Spam detection
        spam_indicators = [
            "congratulations! you won",
            "nigerian prince",
            "lottery",
            "make money fast",
            "free trial",
            "act now",
        ]
        if any(indicator in text for indicator in spam_indicators):
            return EmailCategory.SPAM

        # Automated systems
        automated_senders = [
            "noreply",
            "no-reply",
            "donotreply",
            "automated",
            "system",
            "notification",
            "alert",
            "support",
        ]
        if any(sender_pattern in sender_lower for sender_pattern in automated_senders):
            return EmailCategory.AUTOMATED

        # Marketing and newsletters
        marketing_indicators = [
            "unsubscribe",
            "newsletter",
            "promotional",
            "marketing",
            "offer",
            "deal",
            "discount",
            "sale",
        ]
        if any(indicator in text for indicator in marketing_indicators):
            if "newsletter" in text or "unsubscribe" in text:
                return EmailCategory.NEWSLETTER
            return EmailCategory.MARKETING

        # Professional emails
        professional_indicators = [
            "meeting",
            "conference",
            "proposal",
            "contract",
            "business",
            "project",
            "deadline",
            "schedule",
            "appointment",
        ]
        if any(indicator in text for indicator in professional_indicators):
            return EmailCategory.PROFESSIONAL

        # Default to personal for everything else
        return EmailCategory.PERSONAL

    def calculate_priority(
        self, subject: str, sender: str, body: str, category: EmailCategory
    ) -> Priority:
        """Calculate email priority based on content and context"""
        text = f"{subject} {body}".lower()

        # Critical indicators
        critical_keywords = [
            "emergency",
            "critical",
            "urgent",
            "asap",
            "immediately",
            "deadline today",
            "security breach",
            "account compromised",
        ]
        if any(keyword in text for keyword in critical_keywords):
            return Priority.CRITICAL

        # High priority indicators
        high_keywords = [
            "urgent",
            "important",
            "deadline",
            "meeting today",
            "approval needed",
            "action required",
        ]
        if any(keyword in text for keyword in high_keywords):
            return Priority.HIGH

        # Category-based priority
        if category == EmailCategory.SECURITY:
            return Priority.CRITICAL
        elif category == EmailCategory.PROFESSIONAL:
            return Priority.HIGH
        elif category == EmailCategory.PERSONAL:
            return Priority.MEDIUM
        else:
            return Priority.LOW

    def determine_automation_level(
        self, category: EmailCategory, priority: Priority, sender: str
    ) -> AutomationLevel:
        """Determine appropriate automation level"""

        # No action for spam and suspicious emails
        if category in [EmailCategory.SPAM, EmailCategory.SECURITY]:
            return AutomationLevel.NO_ACTION

        # Fully automated for certain categories
        automated_categories = [EmailCategory.NEWSLETTER, EmailCategory.NOTIFICATION]
        if category in automated_categories and priority == Priority.LOW:
            return AutomationLevel.FULLY_AUTOMATED

        # Manual approval for critical and personal emails
        if priority == Priority.CRITICAL or category == EmailCategory.PERSONAL:
            return AutomationLevel.MANUAL_APPROVAL

        # Semi-automated for professional emails
        if category == EmailCategory.PROFESSIONAL:
            return AutomationLevel.SEMI_AUTOMATED

        return AutomationLevel.SEMI_AUTOMATED

    def is_suspicious_email(self, subject: str, sender: str, body: str) -> bool:
        """Advanced suspicious email detection"""
        # Check for suspicious patterns
        suspicious_patterns = [
            r"click here.*(?:verify|confirm|update)",
            r"(?:suspended|locked).*account",
            r"urgent.*(?:action|response).*required",
            r"congratulations.*(?:won|selected|winner)",
            r"immediate.*(?:action|response|payment)",
        ]

        text = f"{subject} {body}".lower()
        for pattern in suspicious_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True

        # Check sender reputation
        reputation = self.get_sender_reputation(sender)
        if reputation < 0.3:  # Low reputation threshold
            return True

        return False

    def get_sender_reputation(self, sender: str) -> float:
        """Get sender reputation score from database"""
        cursor = self.conn.execute(
            "SELECT reputation_score FROM sender_reputation WHERE email = ?", (sender,)
        )
        result = cursor.fetchone()
        return result[0] if result else 0.5  # Default neutral reputation

    def update_sender_reputation(self, sender: str, is_spam: bool = False):
        """Update sender reputation based on email classification"""
        cursor = self.conn.execute(
            "SELECT reputation_score, email_count, spam_count FROM sender_reputation WHERE email = ?",
            (sender,),
        )
        result = cursor.fetchone()

        if result:
            reputation_score, email_count, spam_count = result
            new_email_count = email_count + 1
            new_spam_count = spam_count + (1 if is_spam else 0)

            # Calculate new reputation (lower is worse)
            spam_ratio = new_spam_count / new_email_count
            new_reputation = max(0.1, 1.0 - spam_ratio)

            self.conn.execute(
                """
                UPDATE sender_reputation 
                SET reputation_score = ?, email_count = ?, spam_count = ?, last_seen = CURRENT_TIMESTAMP
                WHERE email = ?
            """,
                (new_reputation, new_email_count, new_spam_count, sender),
            )
        else:
            initial_reputation = 0.2 if is_spam else 0.7
            self.conn.execute(
                """
                INSERT INTO sender_reputation (email, reputation_score, email_count, spam_count)
                VALUES (?, ?, 1, ?)
            """,
                (sender, initial_reputation, 1 if is_spam else 0),
            )

        self.conn.commit()

    def generate_smart_response(
        self, email_data: Dict, category: EmailCategory, priority: Priority
    ) -> Dict:
        """Generate intelligent response based on email content and context"""
        subject = email_data.get("subject", "")
        sender = email_data.get("sender", "")
        body = email_data.get("body", "")

        # Parse sender name
        sender_name = parseaddr(sender)[0] or sender.split("@")[0]

        # Determine response template
        if "meeting" in body.lower() or "schedule" in body.lower():
            template_key = "meeting_request"
        elif "?" in body or "question" in body.lower():
            template_key = "information_request"
        else:
            template_key = "acknowledgment"

        # Get appropriate template
        if template_key in self.response_templates:
            if template_key == "acknowledgment":
                tone = "professional" if category == EmailCategory.PROFESSIONAL else "casual"
                template = self.response_templates[template_key][tone]
            else:
                template = self.response_templates[template_key]["template"]
        else:
            template = self.response_templates["acknowledgment"]["professional"]

        # Calculate response timeframe based on priority
        timeframe_map = {
            Priority.CRITICAL: "within 2 hours",
            Priority.HIGH: "by end of day",
            Priority.MEDIUM: "within 2 business days",
            Priority.LOW: "within a week",
        }

        # Format response
        response_body = template.format(
            subject=subject,
            sender_name=sender_name,
            timeframe=timeframe_map.get(priority, "soon"),
            signature="[Your Name]",
            topic=self.extract_main_topic(subject, body),
            response_items="• Relevant information\n• Supporting documentation\n• Next steps",
            return_date="[Return Date]",
            emergency_contact="[Emergency Contact]",
        )

        return {
            "to": sender,
            "subject": f"Re: {subject}" if not subject.startswith("Re:") else subject,
            "body": response_body,
            "template_used": template_key,
            "generated_at": datetime.now().isoformat(),
        }

    def extract_main_topic(self, subject: str, body: str) -> str:
        """Extract main topic from email content"""
        # Simple topic extraction - can be enhanced with NLP
        common_topics = [
            "meeting",
            "appointment",
            "project",
            "proposal",
            "contract",
            "payment",
            "invoice",
            "delivery",
            "support",
            "question",
        ]

        text = f"{subject} {body}".lower()
        for topic in common_topics:
            if topic in text:
                return topic

        return "your inquiry"

    def process_email_maintenance(self, email_data: Dict, account_type: str) -> Dict:
        """Comprehensive email processing with maintenance actions"""
        start_time = time.time()  # AiCan Dev Scientific Method: Track processing time

        subject = email_data.get("subject", "")
        sender = email_data.get("sender", "")
        body = email_data.get("body", "")
        message_id = email_data.get("message_id", "")

        # Categorize and prioritize
        category = self.categorize_email(subject, sender, body)
        priority = self.calculate_priority(subject, sender, body, category)
        automation_level = self.determine_automation_level(category, priority, sender)

        # Security check
        is_suspicious = self.is_suspicious_email(subject, sender, body)

        # Update sender reputation
        is_spam = category == EmailCategory.SPAM
        self.update_sender_reputation(sender, is_spam)

        # Determine actions
        actions_taken = []
        response_generated = None

        # Handle different automation levels
        if automation_level == AutomationLevel.FULLY_AUTOMATED:
            if category == EmailCategory.NEWSLETTER:
                actions_taken.append("marked_as_newsletter")
            elif category == EmailCategory.NOTIFICATION:
                actions_taken.append("filed_notification")

        elif automation_level == AutomationLevel.SEMI_AUTOMATED:
            # Generate draft response
            response_generated = self.generate_smart_response(email_data, category, priority)
            actions_taken.append("draft_response_generated")

        elif automation_level == AutomationLevel.NO_ACTION:
            if is_suspicious:
                actions_taken.append("marked_suspicious")
            if category == EmailCategory.SPAM:
                actions_taken.append("marked_spam")

        # Log to database
        self.log_processed_email(
            message_id,
            account_type,
            sender,
            subject,
            category.value,
            priority.value,
            automation_level.value,
            ", ".join(actions_taken),
        )

        # Create audit entry
        self.add_audit_entry(
            "email_processed",
            message_id,
            {
                "category": category.value,
                "priority": priority.value,
                "automation_level": automation_level.value,
                "actions": actions_taken,
                "suspicious": is_suspicious,
            },
        )

        # AiCan Dev Scientific Method: Collect metrics for experiments
        if self.metrics_collector:
            try:
                # Import here to avoid circular dependency
                from experiments.exp_inbox_brain_h1_integration import EmailProcessingMetrics

                latency_ms = (time.time() - start_time) * 1000
                metrics = EmailProcessingMetrics(
                    email_id=message_id,
                    processed_at=datetime.now(),
                    category=category.value,
                    priority=priority.value,
                    sentiment="neutral",  # Basic sentiment (can be enhanced)
                    is_suspicious=is_suspicious,
                    action_taken=", ".join(actions_taken),
                    action_was_useful=len(actions_taken) > 0,  # Heuristic: action taken = useful
                    response_quality_score=0.8 if response_generated else 0.0,
                    style_match_score=0.0,  # Not applicable for maintenance engine
                    latency_ms=latency_ms,
                    had_error=False,
                    error_type=None,
                    was_security_incident=is_suspicious and category == EmailCategory.SECURITY,
                )
                self.metrics_collector.record_email_processing(metrics)
            except Exception as e:
                self.logger.warning(f"Failed to record metrics: {e}")

        return {
            "message_id": message_id,
            "category": category.value,
            "priority": priority.value,
            "automation_level": automation_level.value,
            "actions_taken": actions_taken,
            "response_generated": response_generated,
            "is_suspicious": is_suspicious,
            "processed_at": datetime.now().isoformat(),
        }

    def log_processed_email(
        self,
        message_id: str,
        account: str,
        sender: str,
        subject: str,
        category: str,
        priority: str,
        automation_level: str,
        action_taken: str,
    ):
        """Log processed email to database"""
        self.conn.execute(
            """
            INSERT OR REPLACE INTO processed_emails 
            (message_id, account, sender, subject, category, priority, automation_level, action_taken)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
            (
                message_id,
                account,
                sender,
                subject,
                category,
                priority,
                automation_level,
                action_taken,
            ),
        )
        self.conn.commit()

    def add_audit_entry(self, action: str, email_id: str, details: Dict, success: bool = True):
        """Add entry to audit log"""
        self.conn.execute(
            """
            INSERT INTO audit_log (action, email_id, details, success)
            VALUES (?, ?, ?, ?)
        """,
            (action, email_id, json.dumps(details), success),
        )
        self.conn.commit()

    def process_account_emails(self, account_type: str) -> List[Dict]:
        """Process all emails for a specific account"""
        self.logger.info(f"Processing emails for {account_type} account")

        if not self.config["accounts"][account_type].get("enabled", True):
            self.logger.info(f"Account {account_type} is disabled, skipping")
            return []

        mail = self.connect_imap(account_type)
        if not mail:
            return []

        processed_emails = []

        try:
            mail.select("INBOX")

            # Search for recent emails
            max_emails = self.config["maintenance"]["max_emails_per_batch"]
            since_date = (datetime.now() - timedelta(days=1)).strftime("%d-%b-%Y")

            # Get both read and unread emails for comprehensive processing
            status, messages = mail.search(None, f"SINCE {since_date}")

            if status != "OK" or not messages[0]:
                self.logger.info(f"No recent emails found in {account_type}")
                return processed_emails

            email_ids = messages[0].split()[-max_emails:]  # Get most recent emails

            for email_id in email_ids:
                try:
                    status, msg_data = mail.fetch(email_id, "(RFC822)")
                    if status != "OK":
                        continue

                    email_body = msg_data[0][1]
                    email_message = email.message_from_bytes(email_body)

                    # Extract email details
                    subject = decode_header(email_message["Subject"])[0][0]
                    if isinstance(subject, bytes):
                        subject = subject.decode("utf-8", errors="ignore")

                    sender = email_message["From"]
                    message_id = email_message["Message-ID"] or f"synthetic_{email_id}"

                    # Get email body
                    body = self.extract_email_body(email_message)

                    email_data = {
                        "message_id": message_id,
                        "subject": subject,
                        "sender": sender,
                        "body": body,
                        "received_at": datetime.now().isoformat(),
                    }

                    # Process email
                    processing_result = self.process_email_maintenance(email_data, account_type)
                    processed_emails.append(processing_result)

                    # Save drafts if generated
                    if processing_result.get("response_generated"):
                        self.save_response_draft(
                            processing_result["response_generated"], processing_result, account_type
                        )

                except Exception as e:
                    self.logger.error(f"Error processing email {email_id}: {e}")
                    continue

        finally:
            mail.close()
            mail.logout()

        self.logger.info(f"Processed {len(processed_emails)} emails from {account_type}")
        return processed_emails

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

        return body[:5000]  # Limit body size

    def save_response_draft(self, response: Dict, processing_result: Dict, account_type: str):
        """Save generated response draft"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"draft_{account_type}_{timestamp}_{processing_result['priority']}.json"
        filepath = self.drafts_dir / filename

        draft_data = {
            "response": response,
            "processing_result": processing_result,
            "account_type": account_type,
            "created_at": datetime.now().isoformat(),
            "status": "pending_review",
        }

        with open(filepath, "w") as f:
            json.dump(draft_data, f, indent=2)

        self.logger.info(f"Response draft saved: {filepath}")

    def run_maintenance_cycle(self) -> Dict:
        """Run complete maintenance cycle for all accounts"""
        self.logger.info("Starting email maintenance cycle")

        cycle_results = {
            "started_at": datetime.now().isoformat(),
            "accounts_processed": [],
            "total_emails_processed": 0,
            "drafts_generated": 0,
            "suspicious_emails_found": 0,
            "spam_emails_found": 0,
        }

        for account_type in self.config["accounts"].keys():
            try:
                account_results = self.process_account_emails(account_type)

                # Aggregate statistics
                drafts_count = sum(1 for r in account_results if r.get("response_generated"))
                suspicious_count = sum(1 for r in account_results if r.get("is_suspicious"))
                spam_count = sum(1 for r in account_results if r.get("category") == "spam")

                account_summary = {
                    "account": account_type,
                    "emails_processed": len(account_results),
                    "drafts_generated": drafts_count,
                    "suspicious_emails": suspicious_count,
                    "spam_emails": spam_count,
                }

                cycle_results["accounts_processed"].append(account_summary)
                cycle_results["total_emails_processed"] += len(account_results)
                cycle_results["drafts_generated"] += drafts_count
                cycle_results["suspicious_emails_found"] += suspicious_count
                cycle_results["spam_emails_found"] += spam_count

            except Exception as e:
                self.logger.error(f"Error processing account {account_type}: {e}")
                self.add_audit_entry(
                    "account_processing_error", account_type, {"error": str(e)}, success=False
                )

        cycle_results["completed_at"] = datetime.now().isoformat()

        # Save cycle summary
        summary_file = (
            self.data_dir / f"maintenance_cycle_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(summary_file, "w") as f:
            json.dump(cycle_results, f, indent=2)

        self.logger.info(
            f"Maintenance cycle completed: {cycle_results['total_emails_processed']} emails processed"
        )
        return cycle_results

    def start_continuous_monitoring(self):
        """Start continuous email monitoring"""
        check_interval = self.config["maintenance"]["check_interval_minutes"] * 60

        self.logger.info(
            f"Starting continuous email monitoring (every {check_interval/60} minutes)"
        )

        while True:
            try:
                cycle_results = self.run_maintenance_cycle()
                self.logger.info(
                    f"Cycle completed: {cycle_results['total_emails_processed']} emails processed"
                )
                time.sleep(check_interval)
            except KeyboardInterrupt:
                self.logger.info("Monitoring stopped by user")
                break
            except Exception as e:
                self.logger.error(f"Monitoring error: {e}")
                time.sleep(300)  # Wait 5 minutes before retrying

    def cleanup_old_data(self, days_old: int = None):
        """Clean up old processed emails and drafts"""
        days_old = days_old or self.config["maintenance"]["archive_after_days"]
        cutoff_date = datetime.now() - timedelta(days=days_old)

        # Archive old drafts
        archived_count = 0
        for draft_file in self.drafts_dir.glob("*.json"):
            try:
                file_time = datetime.fromtimestamp(draft_file.stat().st_mtime)
                if file_time < cutoff_date:
                    archive_path = self.archive_dir / draft_file.name
                    draft_file.rename(archive_path)
                    archived_count += 1
            except Exception as e:
                self.logger.error(f"Error archiving {draft_file}: {e}")

        # Clean up old database records
        self.conn.execute(
            "DELETE FROM processed_emails WHERE processed_at < ?", (cutoff_date.isoformat(),)
        )
        self.conn.commit()

        self.logger.info(f"Cleanup completed: {archived_count} files archived")

    def get_status_report(self) -> Dict:
        """Generate comprehensive status report"""
        # Database statistics
        cursor = self.conn.execute(
            """
            SELECT 
                category,
                COUNT(*) as count,
                AVG(CASE WHEN priority = 'critical' THEN 4 
                         WHEN priority = 'high' THEN 3 
                         WHEN priority = 'medium' THEN 2 
                         ELSE 1 END) as avg_priority
            FROM processed_emails 
            WHERE processed_at > date('now', '-7 days')
            GROUP BY category
        """
        )

        category_stats = {
            row[0]: {"count": row[1], "avg_priority": row[2]} for row in cursor.fetchall()
        }

        # Draft statistics
        pending_drafts = len(list(self.drafts_dir.glob("*.json")))

        # Recent activity
        cursor = self.conn.execute(
            """
            SELECT COUNT(*) FROM processed_emails 
            WHERE processed_at > date('now', '-1 day')
        """
        )
        recent_activity = cursor.fetchone()[0]

        return {
            "timestamp": datetime.now().isoformat(),
            "status": "active",
            "category_statistics": category_stats,
            "pending_drafts": pending_drafts,
            "recent_activity_24h": recent_activity,
            "accounts_monitored": len(
                [
                    acc
                    for acc, config in self.config["accounts"].items()
                    if config.get("enabled", True)
                ]
            ),
        }

    def shutdown(self):
        """Graceful shutdown"""
        self.logger.info("Shutting down Email Maintenance Engine")
        self.executor.shutdown(wait=True)
        self.conn.close()
