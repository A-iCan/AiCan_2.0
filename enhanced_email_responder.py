#!/usr/bin/env python3
"""
Enhanced Email Response Generator
Creates more natural, context-aware email responses
"""

import re
from datetime import datetime, timedelta
import json

class EnhancedEmailResponder:
    def __init__(self):
        self.response_templates = {
            # Account & Security Notifications
            "security_alert": {
                "template": "Thank you for the security notification. I've reviewed the alert and appreciate you keeping my account secure. No action needed on my end.",
                "tone": "professional"
            },
            "password_reset": {
                "template": "I've received the password reset notification. Thank you for confirming this change.",
                "tone": "brief"
            },
            "login_notification": {
                "template": "Thank you for the login notification. I acknowledge this activity on my account.",
                "tone": "brief"
            },
            
            # Payment & Financial
            "payment_confirmation": {
                "template": "Thank you for confirming the payment. I've received the receipt for my records.",
                "tone": "professional"
            },
            "payment_reminder": {
                "template": "Thank you for the payment reminder. I'll review my account and ensure the payment is processed on time.",
                "tone": "professional"
            },
            "credit_card_notification": {
                "template": "I've received your notification regarding my credit card account. Thank you for keeping me informed.",
                "tone": "formal"
            },
            
            # Subscriptions & Services
            "subscription_confirmation": {
                "template": "Thank you for confirming my subscription. I appreciate the update.",
                "tone": "friendly"
            },
            "subscription_cancellation": {
                "template": "I acknowledge the subscription change. Thank you for the confirmation.",
                "tone": "neutral"
            },
            "service_update": {
                "template": "Thank you for the service update. I've noted the changes for my reference.",
                "tone": "professional"
            },
            
            # Orders & Deliveries
            "order_confirmation": {
                "template": "Thank you for the order confirmation. I've saved the details for tracking.",
                "tone": "friendly"
            },
            "shipping_notification": {
                "template": "Great! Thank you for the shipping update. I'll watch for the delivery.",
                "tone": "friendly"
            },
            "delivery_confirmation": {
                "template": "Thank you for confirming the delivery. Much appreciated!",
                "tone": "friendly"
            },
            
            # Meeting & Scheduling
            "meeting_request": {
                "template": "Thank you for reaching out about scheduling a meeting. I'll check my calendar and get back to you with my availability within 24 hours.",
                "tone": "professional"
            },
            "appointment_confirmation": {
                "template": "Thank you for confirming our appointment. I have it on my calendar and look forward to it.",
                "tone": "professional"
            },
            
            # Professional & Business
            "business_inquiry": {
                "template": "Thank you for your inquiry. I've received your message and will review it carefully. I'll respond with the information you need within 1-2 business days.",
                "tone": "formal"
            },
            "customer_support": {
                "template": "Thank you for your response. I appreciate your assistance with this matter. Please let me know if you need any additional information from my end.",
                "tone": "professional"
            },
            
            # Academic & Medical
            "academic_communication": {
                "template": "Thank you for your email. I've carefully reviewed your message regarding {subject_context}. I will take the appropriate action and follow up as needed. Please let me know if you require any additional information or clarification from me.",
                "tone": "formal"
            },
            "medical_notification": {
                "template": "Thank you for this important health-related communication. I've reviewed the information and will follow up with the appropriate parties as needed.",
                "tone": "formal"
            }
        }
        
    def analyze_email_context(self, subject, sender, body):
        """Analyze email to determine type and extract context"""
        text = f"{subject} {sender} {body}".lower()
        
        # Extract key context
        context = {
            "type": "general",
            "urgency": "normal",
            "requires_action": False,
            "is_confirmation": False,
            "subject_context": subject
        }
        
        # Security & Account
        if any(word in text for word in ['security', 'login', 'signin', 'sign in', 'device', 'authentication']):
            context["type"] = "security_alert"
        elif any(word in text for word in ['password', 'reset', 'changed']):
            context["type"] = "password_reset"
            
        # Payments
        elif any(word in text for word in ['payment', 'paid', 'receipt', 'invoice', 'transaction']):
            if 'due' in text or 'reminder' in text or 'overdue' in text:
                context["type"] = "payment_reminder"
                context["requires_action"] = True
            else:
                context["type"] = "payment_confirmation"
                
        # Credit Cards
        elif any(word in text for word in ['credit card', 'citi', 'chase', 'amex', 'autopay']):
            context["type"] = "credit_card_notification"
            
        # Subscriptions
        elif any(word in text for word in ['subscription', 'membership', 'plan', 'billing']):
            if any(word in text for word in ['cancel', 'deactivate', 'expire']):
                context["type"] = "subscription_cancellation"
            else:
                context["type"] = "subscription_confirmation"
                
        # Orders & Shipping
        elif any(word in text for word in ['order', 'purchase', 'bought']):
            context["type"] = "order_confirmation"
        elif any(word in text for word in ['shipped', 'shipping', 'tracking', 'delivery']):
            if 'delivered' in text:
                context["type"] = "delivery_confirmation"
            else:
                context["type"] = "shipping_notification"
                
        # Meetings
        elif any(word in text for word in ['meeting', 'schedule', 'appointment', 'call', 'conference']):
            if any(word in text for word in ['request', 'available', 'propose']):
                context["type"] = "meeting_request"
                context["requires_action"] = True
            else:
                context["type"] = "appointment_confirmation"
                
        # Support
        elif any(word in text for word in ['support', 'help', 'assistance', 'ticket']):
            context["type"] = "customer_support"
            
        # Academic/Medical
        elif 'ohsu' in sender.lower() or any(word in text for word in ['professor', 'dr.', 'course', 'grade']):
            context["type"] = "academic_communication"
            context["urgency"] = "high"
        elif any(word in text for word in ['medical', 'health', 'appointment', 'clinic']):
            context["type"] = "medical_notification"
            
        # Business
        elif any(word in text for word in ['proposal', 'inquiry', 'business', 'opportunity']):
            context["type"] = "business_inquiry"
            context["requires_action"] = True
            
        # Check urgency
        if any(word in text for word in ['urgent', 'asap', 'immediately', 'deadline', 'important']):
            context["urgency"] = "high"
            
        # Check if confirmation
        if any(word in text for word in ['confirm', 'acknowledged', 'received', 'complete']):
            context["is_confirmation"] = True
            
        return context
        
    def generate_natural_response(self, subject, sender, body):
        """Generate a natural, context-aware response"""
        context = self.analyze_email_context(subject, sender, body)
        
        # Get base template
        template_info = self.response_templates.get(context["type"], {
            "template": "Thank you for your email. I've received your message and will respond appropriately.",
            "tone": "professional"
        })
        
        response = template_info["template"]
        
        # Customize based on context
        if context["type"] == "academic_communication":
            # Extract specific topic from subject
            topic = subject.replace("Re:", "").replace("Fw:", "").strip()
            response = response.replace("{subject_context}", topic)
            
        # Add urgency acknowledgment
        if context["urgency"] == "high" and context["requires_action"]:
            response = "Thank you for flagging this as urgent. " + response
            
        # Add sender name if personal
        sender_name = self.extract_sender_name(sender)
        if sender_name and template_info["tone"] in ["professional", "formal"]:
            greeting = f"Dear {sender_name},\n\n"
            closing = "\n\nBest regards"
        elif sender_name and template_info["tone"] == "friendly":
            greeting = f"Hi {sender_name},\n\n"
            closing = "\n\nThanks!"
        else:
            greeting = ""
            closing = ""
            
        # Construct final response
        final_response = f"{greeting}{response}{closing}"
        
        return {
            "response": final_response,
            "context": context,
            "tone": template_info["tone"]
        }
        
    def extract_sender_name(self, sender):
        """Extract human name from sender string"""
        # Skip automated senders
        automated_patterns = ['noreply', 'no-reply', 'donotreply', 'notification', 'alert', 'system']
        sender_lower = sender.lower()
        
        for pattern in automated_patterns:
            if pattern in sender_lower:
                return None
                
        # Try to extract name
        # Pattern: "Name" <email@domain.com>
        match = re.match(r'"?([^"<]+)"?\s*<', sender)
        if match:
            name = match.group(1).strip()
            # Filter out company names
            if not any(word in name.lower() for word in ['company', 'team', 'support', 'service', 'store']):
                # Return first name only for friendly tone
                return name.split()[0] if ' ' in name else name
                
        return None
        
    def should_auto_respond(self, subject, sender, body):
        """Determine if email should get automatic response"""
        context = self.analyze_email_context(subject, sender, body)
        
        # Always auto-respond to these types
        auto_respond_types = [
            "security_alert", "password_reset", "login_notification",
            "payment_confirmation", "order_confirmation", "shipping_notification",
            "delivery_confirmation", "subscription_confirmation", "subscription_cancellation"
        ]
        
        # Never auto-respond to these
        manual_types = [
            "academic_communication", "medical_notification", "business_inquiry"
        ]
        
        if context["type"] in auto_respond_types:
            return True, "auto"
        elif context["type"] in manual_types:
            return False, "manual"
        else:
            return False, "draft"

# Integration with existing email maintenance agent
def enhance_email_responder(email_agent):
    """Enhance the email maintenance agent with better responses"""
    responder = EnhancedEmailResponder()
    
    # Override response generation methods
    original_generate = email_agent.generate_auto_response
    original_draft = email_agent.generate_draft_response
    
    def enhanced_auto_response(category, original_email):
        """Enhanced automatic response generation"""
        result = responder.generate_natural_response(
            original_email.get('subject', ''),
            original_email.get('sender', ''),
            original_email.get('body', '')
        )
        
        return {
            'to': original_email.get('sender', ''),
            'subject': f"Re: {original_email.get('subject', '')}" if not original_email.get('subject', '').startswith('Re:') else original_email.get('subject', ''),
            'body': result['response'],
            'category': category,
            'automation_level': 'fully_automated',
            'context': result['context']
        }
        
    def enhanced_draft_response(category, original_email):
        """Enhanced draft response generation"""
        result = responder.generate_natural_response(
            original_email.get('subject', ''),
            original_email.get('sender', ''),
            original_email.get('body', '')
        )
        
        return {
            'to': original_email.get('sender', ''),
            'subject': f"Re: {original_email.get('subject', '')}" if not original_email.get('subject', '').startswith('Re:') else original_email.get('subject', ''),
            'body': result['response'],
            'category': category,
            'automation_level': 'semi_automated',
            'drafted_at': datetime.now().isoformat(),
            'original_email': original_email,
            'context': result['context']
        }
    
    # Replace methods
    email_agent.generate_auto_response = enhanced_auto_response
    email_agent.generate_draft_response = enhanced_draft_response
    
    return email_agent

if __name__ == "__main__":
    # Test the responder
    responder = EnhancedEmailResponder()
    
    test_emails = [
        {
            "subject": "Your payment is due",
            "sender": "Citi Cards <service@citi.com>",
            "body": "Your autopay payment of $125 is scheduled for tomorrow."
        },
        {
            "subject": "Meeting Request: Project Discussion",
            "sender": "John Smith <john@company.com>",
            "body": "Hi, I'd like to schedule a meeting to discuss the project timeline."
        },
        {
            "subject": "Your order has shipped!",
            "sender": "Amazon <shipment@amazon.com>",
            "body": "Your order #123-456 has been shipped and will arrive tomorrow."
        }
    ]
    
    print("Enhanced Email Response Examples:")
    print("=" * 60)
    
    for email in test_emails:
        response = responder.generate_natural_response(
            email["subject"],
            email["sender"], 
            email["body"]
        )
        
        print(f"\nOriginal: {email['subject']}")
        print(f"From: {email['sender']}")
        print(f"Response Type: {response['context']['type']}")
        print(f"Generated Response:\n{response['response']}")
        print("-" * 40)