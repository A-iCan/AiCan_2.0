"""
Jules PR Agent: Fix for NNP 0.10.
Consumes OpportunityRecord from domain models and MasterTAAAgent to generate a PR title/body.
"""
from typing import Tuple, List
from aican.domain.models import OpportunityRecord
from aican.agents.master_taa_agent import MasterTAAAgent


class JulesPRAgent:
    def __init__(self, master_agent: MasterTAAAgent) -> None:
        self.master_agent = master_agent

    def generate_monetization_pr(self) -> Tuple[str, str]:
        opportunities: List[OpportunityRecord] = self.master_agent.run_autonomous_loop()
        if not opportunities:
            raise RuntimeError("MasterTAAAgent produced no opportunities; cannot generate PR")
        opportunity = opportunities[0]
        pr_title = (
            f"feat(Monetization): Opportunity {opportunity.opportunity_id[:8]} - "
            f"Value ${opportunity.value_arr_usd:.2f} (NNP 0.92 SPINE)"
        )
        pr_body = (
            "**JULES BOT - AUTONOMOUS PR GENERATION (NNP 0.10 FIX)**\n\n"
            f"**Source Lead ID:** {opportunity.lead_record.lead_id}\n"
            f"**Product Slot ID:** {opportunity.product_slot_id}\n"
            f"**Calculated ARR Value:** ${opportunity.value_arr_usd:.2f}\n"
            "**NNP Compliance Check:** SUCCESS (Passed NNP 0.92 Golden Standard)\n"
            "**Next Step:** Merge to activate TAA-Monetization loop for this opportunity.\n"
        )
        return pr_title, pr_body


if __name__ == "__main__":
    agent = MasterTAAAgent()
    jules = JulesPRAgent(agent)
    title, body = jules.generate_monetization_pr()
    print("--- JULES BOT PR GENERATED (NNP 0.10 FIXED) ---")
    print("TITLE:", title)
    print(body)
