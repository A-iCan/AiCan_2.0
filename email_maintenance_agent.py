#!/usr/bin/env python3
"""
Comprehensive Email Maintenance Agent
Handles full email management with automated responses and maintenance
"""

import imaplib
import smtplib
import email
import keyring
import json
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path
from email.header import decode_header
# Email MIME imports handled differently in Python 3.13
import re

class EmailMaintenanceAgent:
    def __init__(self):
        self.config_path = Path("/Users/nguythe/AiCan_2.0/config/email_maintenance.json")
        self.drafts_path = Path("/Users/nguythe/AiCan_2.0/data/email_drafts")
        self.sent_path = Path("/Users/nguythe/AiCan_2.0/data/email_sent")
        self.archive_path = Path("/Users/nguythe/AiCan_2.0/data/email_archive")
        
        # Create directories
        for path in [self.drafts_path, self.sent_path, self.archive_path]:
            path.mkdir(parents=True, exist_ok=True)
            
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('/Users/nguythe/AiCan_2.0/logs/email_maintenance.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        self.load_config()
        
    def load_config(self):
        """Load maintenance configuration"""
        default_config = {
            "accounts": {
                "gmail": {
                    "email": "theanhbach@gmail.com",
                    "imap_server": "imap.gmail.com",
                    "imap_port": 993,
                    "smtp_server": "smtp.gmail.com",
                    "smtp_port": 587
                }
            },
            "automation_levels": {
                "fully_automated": [
                    "account_notifications",
                    "subscription_confirmations", 
                    "password_resets",
                    "delivery_notifications",
                    "payment_confirmations"
                ],
                "semi_automated": [
                    "customer_service",
                    "business_inquiries",
                    "meeting_requests",
                    "professional_emails"
                ],
                "manual_approval": [
                    "personal_emails",
                    "sensitive_content",
                    "legal_matters",
                    "job_related"
                ]
            },
            "auto_responses": {
                "account_notifications": "Thank you for the notification. No action needed from my end.",
                "subscription_confirmations": "Thank you for the confirmation.",
                "password_resets": "Password reset acknowledged.",
                "delivery_notifications": "Delivery notification received. Thank you.",
                "payment_confirmations": "Payment confirmation received. Thank you."
            },
            "maintenance": {
                "auto_archive_days": 30,
                "auto_delete_spam": True,
                "organize_by_sender": True,
                "unsubscribe_promotional": False,
                "max_emails_per_run": 50
            }
        }
        
        if self.config_path.exists():
            try:
                with open(self.config_path) as f:
                    self.config = json.load(f)
            except:
                self.config = default_config
        else:
            self.config = default_config
            self.save_config()
            
    def save_config(self):
        """Save configuration to file"""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as f:
            json.dump(self.config, f, indent=2)
            
    def get_credentials(self, account_type):
        """Get stored credentials securely"""
        account_config = self.config['accounts'][account_type]
        email_addr = account_config['email']
        password = keyring.get_password(f"{account_type}_automation", email_addr)
        return email_addr, password
        
    def connect_imap(self, account_type):
        """Connect to IMAP server"""
        account_config = self.config['accounts'][account_type]
        email_addr, password = self.get_credentials(account_type)
        
        try:
            mail = imaplib.IMAP4_SSL(
                account_config['imap_server'], 
                account_config['imap_port']
            )
            mail.login(email_addr, password)
            return mail
        except Exception as e:
            self.logger.error(f"IMAP connection failed for {account_type}: {e}")
            return None
            
    def connect_smtp(self, account_type):
        """Connect to SMTP server for sending emails"""
        account_config = self.config['accounts'][account_type]
        email_addr, password = self.get_credentials(account_type)
        
        try:
            smtp = smtplib.SMTP(
                account_config['smtp_server'], 
                account_config['smtp_port']
            )
            smtp.starttls()
            smtp.login(email_addr, password)
            return smtp
        except Exception as e:
            self.logger.error(f"SMTP connection failed for {account_type}: {e}")
            return None
            
    def classify_email(self, subject, sender, body):
        """Classify email for automation level"""
        text = f"{subject} {body}".lower()
        
        # Check for fully automated categories
        for category in self.config['automation_levels']['fully_automated']:
            if category == "account_notifications" and any(word in text for word in 
                ['account', 'notification', 'alert', 'security', 'login', 'password']):
                return "fully_automated", category
                
            elif category == "subscription_confirmations" and any(word in text for word in
                ['subscription', 'confirm', 'welcome', 'activated', 'deactivated']):
                return "fully_automated", category
                
            elif category == "password_resets" and any(word in text for word in
                ['password', 'reset', 'forgot', 'change password']):
                return "fully_automated", category
                
            elif category == "delivery_notifications" and any(word in text for word in
                ['delivered', 'shipped', 'tracking', 'package', 'delivery']):
                return "fully_automated", category
                
            elif category == "payment_confirmations" and any(word in text for word in
                ['payment', 'paid', 'invoice', 'receipt', 'transaction']):
                return "fully_automated", category
                
        # Check for semi-automated categories
        if any(word in text for word in ['support', 'help', 'customer service', 'inquiry']):
            return "semi_automated", "customer_service"
            
        if any(word in text for word in ['meeting', 'schedule', 'appointment', 'call']):
            return "semi_automated", "meeting_requests"
            
        # Default to manual approval for important/personal emails
        return "manual_approval", "personal_emails"
    
    def generate_auto_response(self, category, original_email):
        """Generate automatic response for fully automated emails"""
        base_response = self.config['auto_responses'].get(category, 
            "Thank you for your email. This is an automated response.")
            
        subject = original_email.get('subject', '')
        sender = original_email.get('sender', '')
        
        # Customize response based on content
        if 'confirm' in subject.lower():
            response = "Thank you for the confirmation. I acknowledge receipt of this notification."
        elif 'security' in subject.lower() or 'login' in subject.lower():
            response = "Security notification acknowledged. Thank you for keeping my account secure."
        elif 'payment' in subject.lower() or 'invoice' in subject.lower():
            response = "Payment notification received and acknowledged. Thank you."
        else:
            response = base_response
            
        return {
            'to': sender,
            'subject': f"Re: {subject}" if not subject.startswith('Re:') else subject,
            'body': response,
            'category': category,
            'automation_level': 'fully_automated'
        }
        
    def send_email(self, account_type, email_data):
        """Send an email"""
        smtp = self.connect_smtp(account_type)
        if not smtp:
            return False
            
        try:
            from_addr, _ = self.get_credentials(account_type)
            
            # Create simple text email
            msg = f"From: {from_addr}\nTo: {email_data['to']}\nSubject: {email_data['subject']}\n\n{email_data['body']}"
            
            smtp.sendmail(from_addr, email_data['to'], msg)
            smtp.quit()
            
            # Log sent email
            sent_record = {
                'sent_at': datetime.now().isoformat(),
                'to': email_data['to'],
                'subject': email_data['subject'],
                'category': email_data.get('category', 'unknown'),
                'automation_level': email_data.get('automation_level', 'manual')
            }
            
            sent_file = self.sent_path / f"sent_{int(time.time())}.json"
            with open(sent_file, 'w') as f:
                json.dump(sent_record, f, indent=2)
                
            self.logger.info(f"Email sent to {email_data['to']}: {email_data['subject']}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send email: {e}")
            return False
        finally:
            try:
                smtp.quit()
            except:
                pass
                
    def process_email_maintenance(self, account_type):
        """Process emails with full maintenance"""
        mail = self.connect_imap(account_type)
        if not mail:
            return {'processed': 0, 'sent': 0, 'archived': 0}
            
        stats = {'processed': 0, 'sent': 0, 'archived': 0}
        
        try:
            mail.select('INBOX')
            
            # Search for recent unread emails
            since_date = (datetime.now() - timedelta(days=1)).strftime("%d-%b-%Y")
            status, messages = mail.search(None, f'UNSEEN SINCE {since_date}')
            
            if status != 'OK' or not messages[0]:
                self.logger.info(f"No new emails found in {account_type}")
                return stats
                
            email_ids = messages[0].split()
            max_emails = self.config['maintenance']['max_emails_per_run']
            
            for email_id in email_ids[:max_emails]:
                try:
                    status, msg_data = mail.fetch(email_id, '(RFC822)')
                    if status != 'OK':
                        continue
                        
                    email_body = msg_data[0][1]
                    email_message = email.message_from_bytes(email_body)
                    
                    # Extract email details
                    subject = decode_header(email_message["Subject"])[0][0]
                    if isinstance(subject, bytes):
                        subject = subject.decode()
                        
                    sender = email_message["From"]
                    
                    # Get email body
                    body = ""
                    if email_message.is_multipart():
                        for part in email_message.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode()
                                break
                    else:
                        body = email_message.get_payload(decode=True).decode()
                        
                    original_email = {
                        'subject': subject,
                        'sender': sender,
                        'body': body,
                        'received_at': datetime.now().isoformat()
                    }
                    
                    # Classify email
                    automation_level, category = self.classify_email(subject, sender, body)
                    
                    stats['processed'] += 1
                    
                    # Handle based on automation level
                    if automation_level == 'fully_automated':
                        # Generate and send automatic response
                        response = self.generate_auto_response(category, original_email)
                        
                        if self.send_email(account_type, response):
                            stats['sent'] += 1
                            
                            # Mark as read and archive
                            mail.store(email_id, '+FLAGS', '\\Seen')
                            stats['archived'] += 1
                            
                            self.logger.info(f"Auto-responded to {category}: {subject[:50]}...")
                            
                    elif automation_level == 'semi_automated':
                        # Create draft for review
                        draft = self.generate_draft_response(category, original_email)
                        self.save_draft(draft, account_type)
                        
                        self.logger.info(f"Draft created for {category}: {subject[:50]}...")
                        
                    else:
                        # Manual approval required - just create draft
                        draft = self.generate_draft_response(category, original_email)
                        draft['requires_manual_approval'] = True
                        self.save_draft(draft, account_type)
                        
                        self.logger.info(f"Manual approval required: {subject[:50]}...")
                        
                except Exception as e:
                    self.logger.error(f"Error processing email {email_id}: {e}")
                    continue
                    
        finally:
            mail.close()
            mail.logout()
            
        return stats
        
    def generate_draft_response(self, category, original_email):
        """Generate draft response for semi-automated emails"""
        subject = original_email.get('subject', '')
        sender = original_email.get('sender', '')
        body = original_email.get('body', '')
        
        # Generate contextual response
        if category == "customer_service":
            response = f"Thank you for contacting customer service. I have received your inquiry and will review the details. I will respond with the requested information or assistance shortly."
            
        elif category == "meeting_requests":
            response = f"Thank you for the meeting request. I will review my calendar and get back to you with my availability. Please let me know if you have any preferred times or dates."
            
        elif category == "business_inquiries":
            response = f"Thank you for your business inquiry. I have received your message and will review the details. I will respond with the information you requested shortly."
            
        else:
            response = f"Thank you for your email. I have received your message and will review it carefully. I will respond appropriately once I have had a chance to consider your request."
            
        return {
            'to': sender,
            'subject': f"Re: {subject}" if not subject.startswith('Re:') else subject,
            'body': response,
            'category': category,
            'automation_level': 'semi_automated',
            'drafted_at': datetime.now().isoformat(),
            'original_email': original_email
        }
        
    def save_draft(self, draft, account_type):
        """Save draft response to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        priority = "high" if draft.get('requires_manual_approval') else "medium"
        filename = f"{account_type}_{timestamp}_{priority}.json"
        filepath = self.drafts_path / filename
        
        with open(filepath, 'w') as f:
            json.dump(draft, f, indent=2)
            
        return filepath
        
    def run_maintenance_cycle(self):
        """Run complete maintenance cycle"""
        self.logger.info("Starting email maintenance cycle...")
        
        total_stats = {'processed': 0, 'sent': 0, 'archived': 0}
        
        for account_type in self.config['accounts'].keys():
            try:
                stats = self.process_email_maintenance(account_type)
                for key in total_stats:
                    total_stats[key] += stats[key]
                    
                self.logger.info(f"{account_type}: {stats}")
                
            except Exception as e:
                self.logger.error(f"Error processing {account_type}: {e}")
                
        self.logger.info(f"Maintenance cycle complete: {total_stats}")
        return total_stats
        
    def start_continuous_maintenance(self):
        """Start continuous email maintenance"""
        check_interval = 900  # 15 minutes
        
        self.logger.info("Starting continuous email maintenance...")
        
        while True:
            try:
                self.run_maintenance_cycle()
                time.sleep(check_interval)
            except KeyboardInterrupt:
                self.logger.info("Email maintenance stopped by user")
                break
            except Exception as e:
                self.logger.error(f"Maintenance error: {e}")
                time.sleep(60)

if __name__ == "__main__":
    import sys
    from enhanced_email_responder import enhance_email_responder
    
    agent = EmailMaintenanceAgent()
    # Enhance with better responses
    agent = enhance_email_responder(agent)
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--run-once":
            stats = agent.run_maintenance_cycle()
            print(f"Maintenance complete: {stats}")
            
        elif sys.argv[1] == "--start-continuous":
            agent.start_continuous_maintenance()
            
        elif sys.argv[1] == "--config":
            print(f"Configuration file: {agent.config_path}")
            print(json.dumps(agent.config, indent=2))
            
    else:
        print("Email Maintenance Agent")
        print("Usage:")
        print("  --run-once         Run single maintenance cycle")
        print("  --start-continuous Start continuous maintenance")
        print("  --config           Show configuration")