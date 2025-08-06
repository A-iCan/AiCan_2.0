#!/usr/bin/env python3
"""
Automated Email Response Processor
Continuously monitors emails and drafts responses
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
import re

class AutomatedEmailProcessor:
    def __init__(self):
        self.config_path = Path("/Users/nguythe/AiCan_2.0/config/email_automation.json")
        self.drafts_path = Path("/Users/nguythe/AiCan_2.0/data/email_drafts")
        self.drafts_path.mkdir(parents=True, exist_ok=True)
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('/Users/nguythe/AiCan_2.0/logs/email_automation.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        self.load_config()
        
    def load_config(self):
        """Load automation configuration"""
        try:
            with open(self.config_path) as f:
                self.config = json.load(f)
        except FileNotFoundError:
            self.logger.error("Configuration not found. Run automated_email_setup.py first")
            raise
            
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
            
    def analyze_email_priority(self, subject, body):
        """Analyze email priority using keywords"""
        priority_keywords = self.config['automation']['priority_keywords']
        text = f"{subject} {body}".lower()
        
        for keyword in priority_keywords:
            if keyword in text:
                return "high"
                
        # Check for time-sensitive patterns
        time_patterns = [
            r'by (?:today|tomorrow|end of (?:day|week))',
            r'deadline.*(?:today|tomorrow)',
            r'meeting.*(?:today|tomorrow)',
            r'asap|urgent|immediately'
        ]
        
        for pattern in time_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return "high"
                
        return "medium"
        
    def needs_response(self, subject, sender, body):
        """Determine if email needs a response"""
        # Skip if from noreply, automated systems
        no_reply_patterns = [
            'noreply', 'no-reply', 'donotreply', 'automated', 
            'notification', 'alert', 'system'
        ]
        
        sender_lower = sender.lower()
        for pattern in no_reply_patterns:
            if pattern in sender_lower:
                return False
                
        # Skip newsletters, marketing
        marketing_indicators = [
            'unsubscribe', 'marketing', 'newsletter', 'promotional',
            'deal', 'sale', 'offer', 'discount'
        ]
        
        text = f"{subject} {body}".lower()
        for indicator in marketing_indicators:
            if indicator in text:
                return False
                
        # Needs response if: questions, requests, personal communication
        response_indicators = [
            r'\?', 'please', 'could you', 'would you', 'can you',
            'request', 'need', 'help', 'meeting', 'schedule',
            'confirm', 'reply', 'respond'
        ]
        
        for pattern in response_indicators:
            if re.search(pattern, text, re.IGNORECASE):
                return True
                
        return False
        
    def draft_response(self, original_email):
        """Draft an appropriate response using AI principles"""
        subject = original_email.get('subject', '')
        sender = original_email.get('sender', '')
        body = original_email.get('body', '')
        
        # Analyze context and tone
        is_formal = any(word in body.lower() for word in ['dear', 'sincerely', 'regards', 'respectfully'])
        is_urgent = self.analyze_email_priority(subject, body) == "high"
        
        # Draft response based on content patterns
        response_draft = self._generate_contextual_response(subject, body, sender, is_formal, is_urgent)
        
        return {
            'to': sender,
            'subject': f"Re: {subject}" if not subject.startswith('Re:') else subject,
            'body': response_draft,
            'priority': self.analyze_email_priority(subject, body),
            'drafted_at': datetime.now().isoformat(),
            'original_email': original_email
        }
        
    def _generate_contextual_response(self, subject, body, sender, is_formal, is_urgent):
        """Generate contextual response based on email content"""
        # Extract key elements
        questions = re.findall(r'[^.!?]*\?[^.!?]*', body)
        meeting_mentions = re.findall(r'meeting|schedule|appointment', body, re.IGNORECASE)
        request_mentions = re.findall(r'please|could you|would you|can you', body, re.IGNORECASE)
        
        greeting = "Dear" if is_formal else "Hi"
        sender_name = sender.split('@')[0].split('.')[0].title()
        
        response_parts = [f"{greeting} {sender_name},"]
        
        # Acknowledge receipt
        if is_urgent:
            response_parts.append("Thank you for your urgent message.")
        else:
            response_parts.append("Thank you for your email.")
            
        # Address specific content
        if questions:
            response_parts.append("Regarding your questions:")
            for i, question in enumerate(questions[:3], 1):  # Limit to 3 questions
                clean_q = question.strip()
                response_parts.append(f"{i}. {clean_q} - I will review this and provide details shortly.")
                
        if meeting_mentions:
            response_parts.append("I note you mentioned scheduling. I'll check my calendar and propose some times that work.")
            
        if request_mentions:
            response_parts.append("I understand you have some requests. Let me review these and get back to you with the information you need.")
            
        # Add next steps
        response_parts.append("I will follow up with a detailed response by [INSERT TIMEFRAME].")
        
        # Closing
        if is_formal:
            response_parts.extend(["", "Best regards,", "[YOUR NAME]"])
        else:
            response_parts.extend(["", "Thanks,", "[YOUR NAME]"])
            
        return "\n".join(response_parts)
        
    def save_draft(self, draft, account_type):
        """Save draft response to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{account_type}_{timestamp}_{draft['priority']}.json"
        filepath = self.drafts_path / filename
        
        with open(filepath, 'w') as f:
            json.dump(draft, f, indent=2)
            
        self.logger.info(f"Draft saved: {filepath}")
        return filepath
        
    def process_account(self, account_type):
        """Process emails for a specific account"""
        self.logger.info(f"Processing {account_type} account...")
        
        mail = self.connect_imap(account_type)
        if not mail:
            return []
            
        drafts_created = []
        
        try:
            mail.select('INBOX')
            
            # Search for unread emails from last 7 days
            since_date = (datetime.now() - timedelta(days=7)).strftime("%d-%b-%Y")
            status, messages = mail.search(None, f'UNSEEN SINCE {since_date}')
            
            if status != 'OK' or not messages[0]:
                self.logger.info(f"No new emails found in {account_type}")
                return drafts_created
                
            email_ids = messages[0].split()
            max_emails = self.config['automation']['max_emails_per_run']
            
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
                    
                    # Check if response needed
                    if self.needs_response(subject, sender, body):
                        draft = self.draft_response(original_email)
                        filepath = self.save_draft(draft, account_type)
                        drafts_created.append(filepath)
                        
                        self.logger.info(f"Draft created for: {subject[:50]}...")
                        
                except Exception as e:
                    self.logger.error(f"Error processing email {email_id}: {e}")
                    continue
                    
        finally:
            mail.close()
            mail.logout()
            
        return drafts_created
        
    def run_automation_cycle(self):
        """Run one complete automation cycle"""
        self.logger.info("Starting automation cycle...")
        
        all_drafts = []
        for account_type in self.config['accounts'].keys():
            try:
                drafts = self.process_account(account_type)
                all_drafts.extend(drafts)
            except Exception as e:
                self.logger.error(f"Error processing {account_type}: {e}")
                
        self.logger.info(f"Automation cycle complete. {len(all_drafts)} drafts created.")
        return all_drafts
        
    def start_continuous_automation(self):
        """Start continuous email monitoring and response drafting"""
        check_interval = self.config['automation']['check_interval_minutes'] * 60
        
        self.logger.info(f"Starting continuous automation (checking every {check_interval/60} minutes)")
        
        while True:
            try:
                self.run_automation_cycle()
                time.sleep(check_interval)
            except KeyboardInterrupt:
                self.logger.info("Automation stopped by user")
                break
            except Exception as e:
                self.logger.error(f"Automation error: {e}")
                time.sleep(60)  # Wait 1 minute before retrying

if __name__ == "__main__":
    import sys
    
    processor = AutomatedEmailProcessor()
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--setup-test":
            # Test connections
            for account in processor.config['accounts'].keys():
                mail = processor.connect_imap(account)
                if mail:
                    print(f"✅ {account} connection successful")
                    mail.logout()
                else:
                    print(f"❌ {account} connection failed")
                    
        elif sys.argv[1] == "--start-automation":
            processor.start_continuous_automation()
            
        elif sys.argv[1] == "--run-once":
            drafts = processor.run_automation_cycle()
            print(f"Created {len(drafts)} draft responses")
            
    else:
        print("Usage:")
        print("  --setup-test      Test email connections")
        print("  --start-automation Start continuous monitoring")
        print("  --run-once        Run single automation cycle")