#!/usr/bin/env python3
from aican.monetization.offer_slots import OfferSlotEngine
from aican.domain.models import LeadRecord, OpportunityRecord
from datetime import datetime


class RevenuePipeline:
    def __init__(self):
        self.engine = OfferSlotEngine()
        self.leads = []
        self.opportunities = []

    def create_lead(self, email, company=None):
        lead = LeadRecord(id=f"L{datetime.now().timestamp()}", email=email, company=company)
        self.leads.append(lead)
        print(f"✅ Lead created: {lead.id}")
        return lead

    def qualify_lead(self, lead_id):
        lead = next((l for l in self.leads if l.id == lead_id), None)
        if not lead:
            return False
        lead.score = 0.8
        ok = lead.qualify()
        if ok:
            print(f"✅ Lead qualified: {lead.id}")
        return ok

    def create_opportunity(self, lead_id, product="AiCan Pro", value=499):
        opp = OpportunityRecord(id=f"O{datetime.now().timestamp()}", lead_id=lead_id, product=product, value=value)
        self.opportunities.append(opp)
        print(f"✅ Opportunity created: ${opp.expected_value()}")
        return opp

    def generate_offer(self, opp_id):
        opp = next((o for o in self.opportunities if o.id == opp_id), None)
        if not opp:
            return None
        offer = self.engine.generate_offer_for_slot(customer_id=opp.lead_id, slot_type="premium")
        print(f"✅ Offer generated: {offer}")
        return offer

    def close_deal(self, opp_id, payment_received):
        opp = next((o for o in self.opportunities if o.id == opp_id), None)
        if opp and payment_received:
            opp.stage = "closed_won"
            print(f"💰 DEAL CLOSED: ${opp.value}")
            return True
        return False

    def run_demo(self):
        print("\n🚀 REVENUE PIPELINE DEMO")
        print("=" * 40)
        lead = self.create_lead("buyer@techcorp.com", "TechCorp")
        self.qualify_lead(lead.id)
        opp = self.create_opportunity(lead.id, value=999)
        self.generate_offer(opp.id)
        self.close_deal(opp.id, payment_received=True)
        print(f"\n📊 Pipeline Summary:")
        print(f"Leads: {len(self.leads)}")
        print(f"Opportunities: {len(self.opportunities)}")
        print(f"Expected Revenue: ${sum(o.expected_value() for o in self.opportunities)}")


if __name__ == "__main__":
    RevenuePipeline().run_demo()


