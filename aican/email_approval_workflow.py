#!/usr/bin/env python3
"""
Email Approval Workflow System
Manages different levels of email automation and approval processes
"""

import json
import smtplib
import logging
from datetime import datetime, timedelta
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Optional, Tuple
from enum import Enum
import keyring
import sqlite3
import threading
from queue import Queue, Empty
import time


class ApprovalStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    SENT = "sent"
    EXPIRED = "expired"


class WorkflowAction(Enum):
    SEND_IMMEDIATELY = "send_immediately"
    QUEUE_FOR_REVIEW = "queue_for_review"
    REQUIRE_APPROVAL = "require_approval"
    BLOCK = "block"


class EmailApprovalWorkflow:
    def __init__(self, config_path: str = None):
        self.base_path = Path("/Users/nguythe/AiCan_2.0")
        self.config_path = (
            config_path or self.base_path / "config" / "email_maintenance_config.json"
        )

        # Directory setup
        self.data_dir = self.base_path / "data" / "email_maintenance"
        self.approval_dir = self.data_dir / "approvals"
        self.sent_dir = self.data_dir / "sent"
        self.logs_dir = self.base_path / "logs" / "email_maintenance"

        # Create directories
        for directory in [self.approval_dir, self.sent_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        # Setup logging
        self.setup_logging()

        # Load configuration
        self.load_config()

        # Setup database
        self.setup_approval_database()

        # Processing queues
        self.immediate_queue = Queue()
        self.approval_queue = Queue()

        # Start background processors
        self.start_background_processors()

    def setup_logging(self):
        """Setup logging for approval workflow"""
        log_file = (
            self.logs_dir / f"approval_workflow_{datetime.now().strftime('%Y%m%d')}.log"
        )

        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - [%(funcName)s:%(lineno)d] - %(message)s",
        )

        self.logger = logging.getLogger(__name__)

        # Add file handler
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - [%(funcName)s:%(lineno)d] - %(message)s"
            )
        )
        self.logger.addHandler(file_handler)

    def load_config(self):
        """Load workflow configuration"""
        try:
            with open(self.config_path) as f:
                self.config = json.load(f)
        except FileNotFoundError:
            self.logger.error("Configuration file not found")
            raise

    def setup_approval_database(self):
        """Setup database for approval tracking"""
        self.db_path = self.data_dir / "approval_workflow.db"
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.db_lock = threading.Lock()

        # Create tables
        with self.db_lock:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS email_approvals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    draft_id TEXT UNIQUE NOT NULL,
                    account_type TEXT NOT NULL,
                    recipient TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    body TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    category TEXT NOT NULL,
                    automation_level TEXT NOT NULL,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    approved_at TIMESTAMP NULL,
                    sent_at TIMESTAMP NULL,
                    approver TEXT NULL,
                    rejection_reason TEXT NULL,
                    expires_at TIMESTAMP NULL
                )
            """
            )

            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS approval_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rule_name TEXT UNIQUE NOT NULL,
                    conditions TEXT NOT NULL,
                    action TEXT NOT NULL,
                    priority INTEGER DEFAULT 0,
                    enabled BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """
            )

            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS workflow_audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    draft_id TEXT NOT NULL,
                    action TEXT NOT NULL,
                    details TEXT,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    user_id TEXT
                )
            """
            )

            self.conn.commit()

        # Initialize default rules if none exist
        self.initialize_default_rules()

    def initialize_default_rules(self):
        """Initialize default approval rules"""
        default_rules = [
            {
                "rule_name": "auto_send_newsletters",
                "conditions": {
                    "category": "newsletter",
                    "automation_level": "fully_automated",
                },
                "action": "send_immediately",
                "priority": 1,
            },
            {
                "rule_name": "auto_send_notifications",
                "conditions": {"category": "notification", "priority": "low"},
                "action": "send_immediately",
                "priority": 1,
            },
            {
                "rule_name": "review_professional_emails",
                "conditions": {
                    "category": "professional",
                    "automation_level": "semi_automated",
                },
                "action": "queue_for_review",
                "priority": 2,
            },
            {
                "rule_name": "require_approval_personal",
                "conditions": {"category": "personal"},
                "action": "require_approval",
                "priority": 3,
            },
            {
                "rule_name": "require_approval_critical",
                "conditions": {"priority": "critical"},
                "action": "require_approval",
                "priority": 1,
            },
            {
                "rule_name": "block_spam",
                "conditions": {"category": "spam"},
                "action": "block",
                "priority": 0,
            },
            {
                "rule_name": "block_suspicious",
                "conditions": {"is_suspicious": True},
                "action": "block",
                "priority": 0,
            },
        ]

        with self.db_lock:
            for rule in default_rules:
                try:
                    self.conn.execute(
                        """
                        INSERT OR IGNORE INTO approval_rules (rule_name, conditions, action, priority)
                        VALUES (?, ?, ?, ?)
                    """,
                        (
                            rule["rule_name"],
                            json.dumps(rule["conditions"]),
                            rule["action"],
                            rule["priority"],
                        ),
                    )
                except Exception as e:
                    self.logger.error(f"Error inserting rule {rule['rule_name']}: {e}")

            self.conn.commit()

    def evaluate_approval_rules(self, draft_data: Dict) -> WorkflowAction:
        """Evaluate approval rules and determine action"""
        with self.db_lock:
            cursor = self.conn.execute(
                """
                SELECT rule_name, conditions, action, priority 
                FROM approval_rules 
                WHERE enabled = TRUE 
                ORDER BY priority ASC
            """
            )

            rules = cursor.fetchall()

        for rule_name, conditions_json, action, priority in rules:
            try:
                conditions = json.loads(conditions_json)

                if self.matches_conditions(draft_data, conditions):
                    self.logger.info(f"Rule matched: {rule_name} -> {action}")
                    return WorkflowAction(action)

            except Exception as e:
                self.logger.error(f"Error evaluating rule {rule_name}: {e}")
                continue

        # Default action
        return WorkflowAction.QUEUE_FOR_REVIEW

    def matches_conditions(self, draft_data: Dict, conditions: Dict) -> bool:
        """Check if draft data matches rule conditions"""
        for key, expected_value in conditions.items():
            if key not in draft_data:
                continue

            actual_value = draft_data[key]

            # Handle different comparison types
            if isinstance(expected_value, bool):
                if actual_value != expected_value:
                    return False
            elif isinstance(expected_value, str):
                if actual_value.lower() != expected_value.lower():
                    return False
            elif isinstance(expected_value, list):
                if actual_value not in expected_value:
                    return False
            else:
                if actual_value != expected_value:
                    return False

        return True

    def process_draft_for_approval(
        self, draft_data: Dict, processing_result: Dict, account_type: str
    ) -> Dict:
        """Process draft through approval workflow"""
        # Combine data for rule evaluation
        evaluation_data = {
            **processing_result,
            "account_type": account_type,
            "recipient": draft_data.get("to", ""),
            "subject": draft_data.get("subject", ""),
            "body": draft_data.get("body", ""),
        }

        # Determine workflow action
        action = self.evaluate_approval_rules(evaluation_data)

        # Generate unique draft ID
        draft_id = f"{account_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hash(draft_data.get('subject', ''))}"

        # Process based on action
        workflow_result = {
            "draft_id": draft_id,
            "action": action.value,
            "processed_at": datetime.now().isoformat(),
        }

        if action == WorkflowAction.SEND_IMMEDIATELY:
            # Queue for immediate sending
            self.immediate_queue.put(
                {
                    "draft_id": draft_id,
                    "draft_data": draft_data,
                    "account_type": account_type,
                    "processing_result": processing_result,
                }
            )
            workflow_result["status"] = "queued_for_sending"

        elif action == WorkflowAction.QUEUE_FOR_REVIEW:
            # Save for review
            self.save_for_review(draft_id, draft_data, processing_result, account_type)
            workflow_result["status"] = "queued_for_review"

        elif action == WorkflowAction.REQUIRE_APPROVAL:
            # Save and require manual approval
            self.save_for_approval(
                draft_id, draft_data, processing_result, account_type
            )
            workflow_result["status"] = "pending_approval"

        elif action == WorkflowAction.BLOCK:
            # Block the email
            self.log_blocked_email(
                draft_id, draft_data, processing_result, account_type
            )
            workflow_result["status"] = "blocked"

        # Log workflow action
        self.log_workflow_action(draft_id, action.value, workflow_result)

        return workflow_result

    def save_for_review(
        self,
        draft_id: str,
        draft_data: Dict,
        processing_result: Dict,
        account_type: str,
    ):
        """Save draft for review (auto-send after timeout)"""
        expires_at = datetime.now() + timedelta(hours=2)  # Auto-send after 2 hours

        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO email_approvals 
                (draft_id, account_type, recipient, subject, body, priority, category, 
                 automation_level, status, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
                (
                    draft_id,
                    account_type,
                    draft_data.get("to", ""),
                    draft_data.get("subject", ""),
                    draft_data.get("body", ""),
                    processing_result.get("priority", "medium"),
                    processing_result.get("category", "unknown"),
                    processing_result.get("automation_level", "semi_automated"),
                    expires_at.isoformat(),
                ),
            )
            self.conn.commit()

        # Save draft file
        draft_file = self.approval_dir / f"{draft_id}_review.json"
        with open(draft_file, "w") as f:
            json.dump(
                {
                    "draft_data": draft_data,
                    "processing_result": processing_result,
                    "account_type": account_type,
                    "expires_at": expires_at.isoformat(),
                    "status": "pending_review",
                },
                f,
                indent=2,
            )

    def save_for_approval(
        self,
        draft_id: str,
        draft_data: Dict,
        processing_result: Dict,
        account_type: str,
    ):
        """Save draft requiring manual approval"""
        expires_at = datetime.now() + timedelta(days=7)  # Expire after 7 days

        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO email_approvals 
                (draft_id, account_type, recipient, subject, body, priority, category, 
                 automation_level, status, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
                (
                    draft_id,
                    account_type,
                    draft_data.get("to", ""),
                    draft_data.get("subject", ""),
                    draft_data.get("body", ""),
                    processing_result.get("priority", "medium"),
                    processing_result.get("category", "unknown"),
                    processing_result.get("automation_level", "manual_approval"),
                    expires_at.isoformat(),
                ),
            )
            self.conn.commit()

        # Save draft file
        draft_file = self.approval_dir / f"{draft_id}_approval.json"
        with open(draft_file, "w") as f:
            json.dump(
                {
                    "draft_data": draft_data,
                    "processing_result": processing_result,
                    "account_type": account_type,
                    "expires_at": expires_at.isoformat(),
                    "status": "pending_approval",
                },
                f,
                indent=2,
            )

    def log_blocked_email(
        self,
        draft_id: str,
        draft_data: Dict,
        processing_result: Dict,
        account_type: str,
    ):
        """Log blocked email for audit purposes"""
        blocked_file = self.data_dir / "blocked_emails.jsonl"

        blocked_entry = {
            "draft_id": draft_id,
            "timestamp": datetime.now().isoformat(),
            "account_type": account_type,
            "recipient": draft_data.get("to", ""),
            "subject": draft_data.get("subject", ""),
            "reason": processing_result.get("category", "unknown"),
            "is_suspicious": processing_result.get("is_suspicious", False),
        }

        with open(blocked_file, "a") as f:
            f.write(json.dumps(blocked_entry) + "\n")

    def log_workflow_action(
        self, draft_id: str, action: str, details: Dict, user_id: str = "system"
    ):
        """Log workflow action to audit trail"""
        with self.db_lock:
            self.conn.execute(
                """
                INSERT INTO workflow_audit (draft_id, action, details, user_id)
                VALUES (?, ?, ?, ?)
            """,
                (draft_id, action, json.dumps(details), user_id),
            )
            self.conn.commit()

    def start_background_processors(self):
        """Start background processing threads"""
        # Immediate sending processor
        immediate_thread = threading.Thread(
            target=self.process_immediate_queue, daemon=True
        )
        immediate_thread.start()

        # Expiration processor
        expiration_thread = threading.Thread(
            target=self.process_expirations, daemon=True
        )
        expiration_thread.start()

    def process_immediate_queue(self):
        """Process emails that should be sent immediately"""
        while True:
            try:
                item = self.immediate_queue.get(timeout=30)

                success = self.send_email(item["draft_data"], item["account_type"])

                if success:
                    self.mark_as_sent(item["draft_id"])
                    self.logger.info(f"Email sent immediately: {item['draft_id']}")
                else:
                    self.logger.error(f"Failed to send email: {item['draft_id']}")

                self.immediate_queue.task_done()

            except Empty:
                continue
            except Exception as e:
                self.logger.error(f"Error processing immediate queue: {e}")

    def process_expirations(self):
        """Process expired approvals and reviews"""
        while True:
            try:
                time.sleep(300)  # Check every 5 minutes

                now = datetime.now().isoformat()

                with self.db_lock:
                    # Find expired items
                    cursor = self.conn.execute(
                        """
                        SELECT draft_id, account_type FROM email_approvals 
                        WHERE status = 'pending' AND expires_at < ?
                    """,
                        (now,),
                    )

                    expired_items = cursor.fetchall()

                    # Mark as expired
                    self.conn.execute(
                        """
                        UPDATE email_approvals 
                        SET status = 'expired' 
                        WHERE status = 'pending' AND expires_at < ?
                    """,
                        (now,),
                    )

                    self.conn.commit()

                for draft_id, account_type in expired_items:
                    self.logger.info(f"Draft expired: {draft_id}")

                    # For review items, auto-send on expiration
                    if "_review.json" in draft_id:
                        self.auto_send_expired_review(draft_id, account_type)

            except Exception as e:
                self.logger.error(f"Error processing expirations: {e}")

    def auto_send_expired_review(self, draft_id: str, account_type: str):
        """Auto-send expired review items"""
        draft_file = self.approval_dir / f"{draft_id}_review.json"

        if draft_file.exists():
            try:
                with open(draft_file) as f:
                    draft_info = json.load(f)

                success = self.send_email(draft_info["draft_data"], account_type)

                if success:
                    self.mark_as_sent(draft_id)
                    self.logger.info(f"Auto-sent expired review: {draft_id}")

            except Exception as e:
                self.logger.error(f"Error auto-sending expired review {draft_id}: {e}")

    def send_email(self, draft_data: Dict, account_type: str) -> bool:
        """Send email using SMTP"""
        try:
            account_config = self.config["accounts"][account_type]
            email_addr, password = self.get_credentials(account_type)

            # Create message
            msg = MIMEMultipart()
            msg["From"] = email_addr
            msg["To"] = draft_data["to"]
            msg["Subject"] = draft_data["subject"]

            # Add body
            body = MIMEText(draft_data["body"], "plain")
            msg.attach(body)

            # Send via SMTP
            with smtplib.SMTP(
                account_config["smtp_server"], account_config["smtp_port"]
            ) as server:
                server.starttls()
                server.login(email_addr, password)
                server.send_message(msg)

            return True

        except Exception as e:
            self.logger.error(f"Error sending email: {e}")
            return False

    def get_credentials(self, account_type: str) -> Tuple[str, str]:
        """Get stored credentials"""
        account_config = self.config["accounts"][account_type]
        email_addr = account_config["email"]
        password = keyring.get_password(f"{account_type}_maintenance", email_addr)

        if not password:
            raise ValueError(f"No credentials found for {account_type}")

        return email_addr, password

    def mark_as_sent(self, draft_id: str):
        """Mark draft as sent"""
        with self.db_lock:
            self.conn.execute(
                """
                UPDATE email_approvals 
                SET status = 'sent', sent_at = CURRENT_TIMESTAMP 
                WHERE draft_id = ?
            """,
                (draft_id,),
            )
            self.conn.commit()

        # Move draft file to sent folder
        for ext in ["_review.json", "_approval.json"]:
            draft_file = self.approval_dir / f"{draft_id}{ext}"
            if draft_file.exists():
                sent_file = self.sent_dir / f"{draft_id}{ext}"
                draft_file.rename(sent_file)
                break

    def approve_draft(self, draft_id: str, approver: str = "user") -> bool:
        """Manually approve a draft"""
        try:
            with self.db_lock:
                # Update database
                self.conn.execute(
                    """
                    UPDATE email_approvals 
                    SET status = 'approved', approved_at = CURRENT_TIMESTAMP, approver = ?
                    WHERE draft_id = ? AND status = 'pending'
                """,
                    (approver, draft_id),
                )

                if self.conn.rowcount == 0:
                    return False

                self.conn.commit()

            # Load draft and send
            draft_file = self.approval_dir / f"{draft_id}_approval.json"
            if draft_file.exists():
                with open(draft_file) as f:
                    draft_info = json.load(f)

                success = self.send_email(
                    draft_info["draft_data"], draft_info["account_type"]
                )

                if success:
                    self.mark_as_sent(draft_id)
                    self.log_workflow_action(
                        draft_id, "approved_and_sent", {"approver": approver}, approver
                    )
                    return True

            return False

        except Exception as e:
            self.logger.error(f"Error approving draft {draft_id}: {e}")
            return False

    def reject_draft(self, draft_id: str, reason: str, rejector: str = "user") -> bool:
        """Reject a draft"""
        try:
            with self.db_lock:
                self.conn.execute(
                    """
                    UPDATE email_approvals 
                    SET status = 'rejected', rejection_reason = ?
                    WHERE draft_id = ? AND status = 'pending'
                """,
                    (reason, draft_id),
                )

                if self.conn.rowcount == 0:
                    return False

                self.conn.commit()

            self.log_workflow_action(
                draft_id, "rejected", {"reason": reason, "rejector": rejector}, rejector
            )
            return True

        except Exception as e:
            self.logger.error(f"Error rejecting draft {draft_id}: {e}")
            return False

    def get_pending_approvals(self) -> List[Dict]:
        """Get all pending approvals"""
        with self.db_lock:
            cursor = self.conn.execute(
                """
                SELECT draft_id, account_type, recipient, subject, priority, 
                       category, created_at, expires_at
                FROM email_approvals 
                WHERE status = 'pending'
                ORDER BY priority DESC, created_at ASC
            """
            )

            pending = []
            for row in cursor.fetchall():
                pending.append(
                    {
                        "draft_id": row[0],
                        "account_type": row[1],
                        "recipient": row[2],
                        "subject": row[3],
                        "priority": row[4],
                        "category": row[5],
                        "created_at": row[6],
                        "expires_at": row[7],
                    }
                )

        return pending

    def get_approval_statistics(self) -> Dict:
        """Get approval workflow statistics"""
        with self.db_lock:
            # Total counts by status
            cursor = self.conn.execute(
                """
                SELECT status, COUNT(*) 
                FROM email_approvals 
                GROUP BY status
            """
            )
            status_counts = dict(cursor.fetchall())

            # Recent activity (last 24 hours)
            cursor = self.conn.execute(
                """
                SELECT COUNT(*) FROM email_approvals 
                WHERE created_at > datetime('now', '-1 day')
            """
            )
            recent_activity = cursor.fetchone()[0]

            # Average processing time for sent emails
            cursor = self.conn.execute(
                """
                SELECT AVG(julianday(sent_at) - julianday(created_at)) * 24 * 60
                FROM email_approvals 
                WHERE status = 'sent' AND sent_at IS NOT NULL
            """
            )
            avg_processing_minutes = cursor.fetchone()[0] or 0

        return {
            "timestamp": datetime.now().isoformat(),
            "status_counts": status_counts,
            "recent_activity_24h": recent_activity,
            "average_processing_minutes": round(avg_processing_minutes, 2),
            "pending_count": status_counts.get("pending", 0),
            "queue_size": self.immediate_queue.qsize(),
        }
