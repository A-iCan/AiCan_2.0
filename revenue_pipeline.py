#!/usr/bin/env python3
"""
Revenue Pipeline - End-to-end monetization workflow
Connects OfferSlotEngine + Domain Models + Deal Tracking
"""

import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from aican.domain.models import new_lead, new_opportunity, LeadRecord, OpportunityRecord
from aican.monetization.offer_slots import OfferSlotEngine


class RevenuePipeline:
    """
    End-to-end revenue pipeline that orchestrates:
    1. Lead creation and qualification
    2. Opportunity management
    3. Personalized offer generation
    4. Deal tracking and conversion
    """

    def __init__(self, config_path: str = "config/offer_slots.json"):
        self.engine = OfferSlotEngine(config_path)
        self.leads: List[LeadRecord] = []
        self.opportunities: List[OpportunityRecord] = []
        self.deals: List[Dict[str, Any]] = []

    def create_lead(
        self,
        email: str,
        name: Optional[str] = None,
        source: str = "api",
        **metadata
    ) -> LeadRecord:
        """
        Step 1: Create a new lead

        Args:
            email: Lead's email address
            name: Lead's name (optional)
            source: Acquisition source
            **metadata: Additional metadata

        Returns:
            New LeadRecord instance
        """
        lead = new_lead(
            email=email,
            name=name,
            source=source,
            **metadata
        )
        self.leads.append(lead)
        print(f"✅ Lead created: {lead.id} ({email})")
        return lead

    def qualify_lead(
        self,
        lead: LeadRecord,
        score: float = 0.8
    ) -> LeadRecord:
        """
        Step 2: Qualify a lead for sales follow-up

        Args:
            lead: Lead to qualify
            score: Qualification score (0.0-1.0)

        Returns:
            Updated lead with qualification tag
        """
        qualified_lead = lead.with_tag("qualified").with_metadata(
            qualification_score=score,
            qualified_at=datetime.now().isoformat()
        )

        # Update in list
        self.leads = [qualified_lead if l.id == lead.id else l for l in self.leads]

        print(f"✅ Lead qualified: {lead.id} (score: {score})")
        return qualified_lead

    def create_opportunity(
        self,
        lead: LeadRecord,
        product_sku: str = "aican-pro-monthly",
        estimated_value: float = 99.0,
        probability: float = 0.5
    ) -> OpportunityRecord:
        """
        Step 3: Create sales opportunity from qualified lead

        Args:
            lead: Associated lead
            product_sku: Product identifier
            estimated_value: Deal value in USD
            probability: Close probability (0.0-1.0)

        Returns:
            New OpportunityRecord instance
        """
        opp = new_opportunity(
            lead_id=lead.id,
            stage="new",
            product_sku=product_sku,
            estimated_value_usd=estimated_value,
            probability=probability
        )
        self.opportunities.append(opp)

        expected_value = estimated_value * probability
        print(f"✅ Opportunity created: {opp.id} (expected value: ${expected_value:.2f})")
        return opp

    def generate_offer(
        self,
        opportunity: OpportunityRecord,
        slot_id: str = "automation_run_success",
        context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Step 4: Generate personalized offer for opportunity

        Args:
            opportunity: Sales opportunity
            slot_id: Offer slot to use
            context: Additional context for offer generation

        Returns:
            Offer dict if generated, None if no offer available
        """
        lead = next((l for l in self.leads if l.id == opportunity.lead_id), None)
        if not lead:
            print(f"❌ Lead not found for opportunity {opportunity.id}")
            return None

        # Build context for OfferSlotEngine
        offer_context = {
            "status": "success",
            "user": {
                "id": lead.id,
                "plan": context.get("plan", "free") if context else "free",
                "automation_runs_count": context.get("automation_runs_count", 5) if context else 5
            }
        }
        if context:
            offer_context.update(context)

        # Get offer from engine
        offer = self.engine.get_offer(
            slot_id=slot_id,
            event="automation_run_completed",
            context=offer_context
        )

        if offer:
            # Track impression
            self.engine.track_impression(offer["slot_id"], offer["variant_id"], lead.id)

            # Create deal record
            deal = {
                "id": f"deal_{int(datetime.now().timestamp() * 1000)}",
                "opportunity_id": opportunity.id,
                "lead_id": lead.id,
                "offer": offer,
                "created_at": datetime.now().isoformat(),
                "status": "pending"
            }
            self.deals.append(deal)

            print(f"✅ Offer generated: {offer['offer_id']} for {lead.email}")
            return deal
        else:
            print(f"ℹ️  No offer available for opportunity {opportunity.id}")
            return None

    def track_click(self, deal_id: str) -> bool:
        """
        Track when user clicks on an offer

        Args:
            deal_id: Deal identifier

        Returns:
            True if tracked successfully
        """
        deal = next((d for d in self.deals if d["id"] == deal_id), None)
        if not deal:
            print(f"❌ Deal not found: {deal_id}")
            return False

        # Track in engine
        offer = deal["offer"]
        lead_id = deal["lead_id"]
        self.engine.track_click(offer["slot_id"], offer["variant_id"], lead_id)

        # Update deal status
        deal["status"] = "clicked"
        deal["clicked_at"] = datetime.now().isoformat()

        print(f"✅ Click tracked for deal {deal_id}")
        return True

    def close_deal(
        self,
        deal_id: str,
        revenue: float,
        notes: str = ""
    ) -> bool:
        """
        Step 5: Close deal and record revenue

        Args:
            deal_id: Deal to close
            revenue: Actual revenue received
            notes: Closing notes

        Returns:
            True if closed successfully
        """
        deal = next((d for d in self.deals if d["id"] == deal_id), None)
        if not deal:
            print(f"❌ Deal not found: {deal_id}")
            return False

        # Track conversion in engine
        offer = deal["offer"]
        lead_id = deal["lead_id"]
        self.engine.track_conversion(
            offer["slot_id"],
            offer["variant_id"],
            lead_id,
            revenue,
            "purchase_completed"
        )

        # Update deal
        deal["status"] = "converted"
        deal["revenue"] = revenue
        deal["closed_at"] = datetime.now().isoformat()

        # Update opportunity
        opp = next((o for o in self.opportunities if o.id == deal["opportunity_id"]), None)
        if opp:
            updated_opp = opp.advance_stage("closed_won", notes)
            self.opportunities = [updated_opp if o.id == opp.id else o for o in self.opportunities]

        print(f"💰 DEAL CLOSED: ${revenue:.2f} - {deal_id}")
        return True

    def get_pipeline_metrics(self) -> Dict[str, Any]:
        """
        Get current pipeline metrics

        Returns:
            Dictionary with key metrics
        """
        total_leads = len(self.leads)
        qualified_leads = len([l for l in self.leads if "qualified" in l.tags])
        total_opportunities = len(self.opportunities)
        open_opportunities = len([o for o in self.opportunities if not o.stage.startswith("closed_")])

        total_deals = len(self.deals)
        converted_deals = len([d for d in self.deals if d["status"] == "converted"])

        total_revenue = sum(d.get("revenue", 0) for d in self.deals if d["status"] == "converted")
        expected_revenue = sum(
            o.estimated_value_usd * o.probability
            for o in self.opportunities
            if o.estimated_value_usd and o.probability and not o.stage.startswith("closed_")
        )

        return {
            "leads": {
                "total": total_leads,
                "qualified": qualified_leads,
                "qualification_rate": qualified_leads / total_leads if total_leads > 0 else 0
            },
            "opportunities": {
                "total": total_opportunities,
                "open": open_opportunities,
                "expected_revenue": expected_revenue
            },
            "deals": {
                "total": total_deals,
                "converted": converted_deals,
                "conversion_rate": converted_deals / total_deals if total_deals > 0 else 0
            },
            "revenue": {
                "actual": total_revenue,
                "expected": expected_revenue,
                "total_pipeline": total_revenue + expected_revenue
            }
        }

    def run_demo(self):
        """
        Run full pipeline demonstration
        """
        print("\n" + "=" * 60)
        print("🚀 REVENUE PIPELINE DEMO")
        print("=" * 60 + "\n")

        # Create leads
        lead1 = self.create_lead("buyer@techcorp.com", "John Smith", "website", company="TechCorp")
        lead2 = self.create_lead("client@startup.io", "Jane Doe", "referral", company="Startup Inc")

        print()

        # Qualify leads
        lead1 = self.qualify_lead(lead1, score=0.85)
        lead2 = self.qualify_lead(lead2, score=0.75)

        print()

        # Create opportunities
        opp1 = self.create_opportunity(lead1, "aican-pro-monthly", 99.0, 0.7)
        opp2 = self.create_opportunity(lead2, "aican-enterprise-annual", 1200.0, 0.4)

        print()

        # Generate offers
        deal1 = self.generate_offer(
            opp1,
            slot_id="automation_run_success",
            context={"plan": "free", "automation_runs_count": 8}
        )
        deal2 = self.generate_offer(
            opp2,
            slot_id="automation_run_success",
            context={"plan": "free", "automation_runs_count": 5}
        )

        print()

        # Track clicks
        if deal1:
            self.track_click(deal1["id"])

        if deal2:
            self.track_click(deal2["id"])

        print()

        # Close first deal
        if deal1:
            self.close_deal(deal1["id"], revenue=99.0, notes="Customer signed up for monthly plan")

        print()

        # Show metrics
        metrics = self.get_pipeline_metrics()
        print("=" * 60)
        print("📊 PIPELINE METRICS")
        print("=" * 60)
        print(json.dumps(metrics, indent=2))
        print()

        print("=" * 60)
        print(f"💰 Total Revenue: ${metrics['revenue']['actual']:.2f}")
        print(f"📈 Expected Revenue: ${metrics['revenue']['expected']:.2f}")
        print(f"🎯 Conversion Rate: {metrics['deals']['conversion_rate']:.1%}")
        print("=" * 60)


def main():
    """Main entry point"""
    pipeline = RevenuePipeline()
    pipeline.run_demo()


if __name__ == "__main__":
    main()
