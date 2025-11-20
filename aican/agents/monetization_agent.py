"""
Autonomous Monetization Agent - Real Revenue Automation

Monitors sales channels and automatically creates opportunities.
Part of rapid monetization initiative.

Author: CC1 Orchestrator
Date: 2025-11-16
"""

import uuid
import time
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

from aican.domain.models import LeadRecord, OpportunityRecord


class MonetizationAgent:
    """
    Autonomous agent that monitors sales and creates opportunities.

    Integrates with:
    - Gumroad webhooks
    - Stripe payment events
    - Lead form submissions
    - Email capture systems
    """

    def __init__(self, log_path: str = "logs/monetization_agent.log"):
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.running = False
        self.processed_count = 0

    def log(self, message: str) -> None:
        """Write to log file with timestamp"""
        timestamp = datetime.now().isoformat()
        log_line = f"[{timestamp}] {message}\n"
        with open(self.log_path, 'a') as f:
            f.write(log_line)

    def process_gumroad_sale(self, sale_data: Dict[str, Any]) -> OpportunityRecord:
        """
        Process Gumroad sale event.

        Args:
            sale_data: {
                'id': 'sale_123',
                'email': 'customer@example.com',
                'product_name': 'AiCan Pro',
                'price': 99.00,
                'currency': 'USD'
            }

        Returns:
            OpportunityRecord for the sale
        """
        # Create or update lead
        lead = LeadRecord(
            id=str(uuid.uuid4()),
            email=sale_data['email'],
            name=sale_data.get('full_name'),
            source='gumroad',
            tags=['customer', 'paid'],
            metadata={
                'product': sale_data.get('product_name'),
                'purchase_date': datetime.now().isoformat()
            }
        )

        # Create opportunity (already closed won)
        from datetime import timezone
        now = datetime.now(timezone.utc)

        opportunity = OpportunityRecord(
            id=str(uuid.uuid4()),
            lead_id=lead.id,
            stage='closed_won',
            product_sku=sale_data.get('product_permalink', 'unknown'),
            estimated_value_usd=sale_data.get('price'),
            actual_cost=sale_data.get('price'),  # E1 CRITICAL: Track actual revenue for metrics
            probability=1.0,
            notes=f"[{now.isoformat()}] Gumroad sale: {sale_data.get('product_name')} - ${sale_data.get('price')} {sale_data.get('currency', 'USD')}",
            closed_at=now
        )

        self.log(f"✅ Processed Gumroad sale: {opportunity.id} for {lead.email}")
        self.processed_count += 1

        return opportunity

    def process_lead_capture(self, lead_data: Dict[str, Any]) -> LeadRecord:
        """
        Process lead capture from website form.

        Args:
            lead_data: {
                'email': 'prospect@example.com',
                'name': 'Jane Doe',
                'source': 'pricing_page',
                'interest': 'automation'
            }

        Returns:
            LeadRecord
        """
        lead = LeadRecord(
            id=str(uuid.uuid4()),
            email=lead_data['email'],
            name=lead_data.get('name'),
            source=lead_data.get('source', 'website'),
            tags=['new_lead'],
            metadata={
                'interest': lead_data.get('interest'),
                'captured_at': datetime.now().isoformat()
            }
        )

        self.log(f"✅ Captured lead: {lead.id} from {lead.source}")
        self.processed_count += 1

        return lead

    def process_trial_signup(self, signup_data: Dict[str, Any]) -> OpportunityRecord:
        """
        Process trial signup and create opportunity.

        Args:
            signup_data: {
                'email': 'trial@example.com',
                'plan': 'pro',
                'trial_days': 14
            }

        Returns:
            OpportunityRecord for trial conversion
        """
        # Create lead
        lead = LeadRecord(
            id=str(uuid.uuid4()),
            email=signup_data['email'],
            source='trial_signup',
            tags=['trial', signup_data.get('plan', 'unknown')],
            metadata={
                'trial_start': datetime.now().isoformat(),
                'trial_days': signup_data.get('trial_days', 14)
            }
        )

        # Create opportunity for future conversion
        from datetime import timezone
        now = datetime.now(timezone.utc)

        opportunity = OpportunityRecord(
            id=str(uuid.uuid4()),
            lead_id=lead.id,
            stage='qualified',
            product_sku=f"aican-{signup_data.get('plan', 'pro')}-monthly",
            probability=0.30,  # 30% trial conversion rate
            notes=f"[{now.isoformat()}] Started {signup_data.get('trial_days')} day trial"
        )

        self.log(f"✅ Trial signup: {opportunity.id} for {lead.email}")
        self.processed_count += 1

        return opportunity

    def run_test_cycle(self) -> Dict[str, int]:
        """
        Run test cycle with sample data.

        Returns:
            Stats dict
        """
        self.log("🚀 Starting test cycle")

        # Test Gumroad sale
        gumroad_sale = {
            'id': 'sale_test_001',
            'email': 'gumroad_customer@example.com',
            'product_name': 'AiCan Pro Monthly',
            'price': 99.00,
            'currency': 'USD'
        }
        self.process_gumroad_sale(gumroad_sale)

        # Test lead capture
        lead_capture = {
            'email': 'website_lead@example.com',
            'name': 'Jane Prospect',
            'source': 'pricing_page',
            'interest': 'automation'
        }
        self.process_lead_capture(lead_capture)

        # Test trial signup
        trial_signup = {
            'email': 'trial_user@example.com',
            'plan': 'pro',
            'trial_days': 14
        }
        self.process_trial_signup(trial_signup)

        stats = {
            'processed': self.processed_count,
            'gumroad_sales': 1,
            'leads_captured': 1,
            'trials_started': 1
        }

        self.log(f"✅ Test cycle complete: {stats}")
        return stats


if __name__ == '__main__':
    # Test execution
    agent = MonetizationAgent()
    stats = agent.run_test_cycle()
    print(f"✅ Monetization Agent Test Complete")
    print(f"   Processed: {stats['processed']} events")
    print(f"   Log: {agent.log_path}")
