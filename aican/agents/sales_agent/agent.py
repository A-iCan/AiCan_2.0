"""
SalesAgent - Core agent for lead management, qualification, and sales automation.

Framework: AiCan Dev Scientific Method
Authority: SOP v24.1
Mode: OPERATIONAL (Using STUB tools for rapid iteration)
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from .tools.crm_connector import CRMConnector


@dataclass
class LeadScore:
    """Result of lead scoring analysis."""
    lead_id: str
    score: float  # 0-100
    confidence: float  # 0-1.0
    recommendation: str  # "engage", "nurture", "reject"
    reason: str


class SalesAgent:
    """
    SalesAgent: Autonomous sales operations agent.

    Capabilities:
    - Lead retrieval and analysis
    - Lead qualification and scoring
    - Opportunity tracking
    - Activity logging

    Dependencies:
    - CRMConnector: Interface to CRM system
    """

    def __init__(self, crm_api_key: Optional[str] = None):
        """
        Initialize the SalesAgent with CRM connection.

        Args:
            crm_api_key: API key for CRM authentication
        """
        self.crm = CRMConnector(api_key=crm_api_key)
        self.name = "SalesAgent"
        self.version = "1.0.0"
        self.status = "initialized"
        print(f"[{self.name}] Initialized - Ready for lead operations")

    def get_lead(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve lead data from CRM.

        Args:
            lead_id: ID of the lead to retrieve

        Returns:
            Lead data dictionary or None
        """
        print(f"[{self.name}] Retrieving lead: {lead_id}")
        return self.crm.get_lead(lead_id)

    def score_lead(self, lead: Dict[str, Any]) -> LeadScore:
        """
        Score a lead based on value and engagement metrics.

        Args:
            lead: Lead data dictionary

        Returns:
            LeadScore with recommendation
        """
        print(f"[{self.name}] Scoring lead: {lead['name']}")

        value = lead.get("value", 0)
        interest = lead.get("interest", "").lower()
        history = lead.get("history", "").lower()

        # Simple scoring algorithm
        base_score = (value / 50000) * 100

        # Interest modifiers
        if "high" in interest:
            base_score += 20
        elif "medium" in interest:
            base_score += 10

        # History modifiers
        interaction_count = interest.count("interaction")
        base_score += min(10, interaction_count * 5)

        # Cap score at 100 (after all bonuses applied)
        base_score = min(100, base_score)

        # Calculate confidence based on available data
        confidence = 0.7 if value > 0 else 0.3

        # Generate recommendation
        if base_score >= 70:
            recommendation = "engage"
            reason = "High-value lead with strong interest signals"
        elif base_score >= 50:
            recommendation = "nurture"
            reason = "Promising lead requiring additional engagement"
        else:
            recommendation = "reject"
            reason = "Low-value lead or insufficient interest"

        return LeadScore(
            lead_id=lead["id"],
            score=base_score,
            confidence=confidence,
            recommendation=recommendation,
            reason=reason
        )

    def process_lead(self, lead_id: str) -> Dict[str, Any]:
        """
        Complete workflow: retrieve, score, and log lead processing.

        Args:
            lead_id: ID of lead to process

        Returns:
            Processing result with score and recommendation
        """
        print(f"\n[{self.name}] ========== PROCESSING LEAD: {lead_id} ==========")

        # Step 1: Retrieve lead
        lead = self.get_lead(lead_id)
        if not lead:
            print(f"[{self.name}] ERROR: Lead not found")
            return {"status": "error", "message": "Lead not found"}

        print(f"[{self.name}] Lead retrieved: {lead['name']} (Company: {lead['company']})")

        # Step 2: Score lead
        score_result = self.score_lead(lead)
        print(f"[{self.name}] Score: {score_result.score:.1f}/100 | "
              f"Recommendation: {score_result.recommendation} | "
              f"Confidence: {score_result.confidence:.1%}")
        print(f"[{self.name}] Reason: {score_result.reason}")

        # Step 3: Log activity
        activity_msg = f"Lead scored ({score_result.recommendation}): {score_result.reason}"
        log_result = self.crm.log_activity(lead_id, "automation", activity_msg)
        print(f"[{self.name}] Activity logged: {log_result['status']}")

        # Step 4: Update status if needed
        if score_result.recommendation == "engage":
            status_result = self.crm.update_lead_status(lead_id, "qualified")
            print(f"[{self.name}] Status updated: {status_result['new_status']}")

        print(f"[{self.name}] ========== PROCESSING COMPLETE ==========\n")

        return {
            "status": "success",
            "lead_id": lead_id,
            "lead_name": lead["name"],
            "score": score_result.score,
            "recommendation": score_result.recommendation,
            "confidence": score_result.confidence
        }

    def process_leads_batch(self, lead_ids: List[str]) -> List[Dict[str, Any]]:
        """
        Process multiple leads in batch.

        Args:
            lead_ids: List of lead IDs to process

        Returns:
            List of processing results
        """
        print(f"\n[{self.name}] Processing {len(lead_ids)} leads in batch\n")
        results = []

        for lead_id in lead_ids:
            result = self.process_lead(lead_id)
            results.append(result)

        # Summary
        successful = sum(1 for r in results if r.get("status") == "success")
        print(f"[{self.name}] Batch complete: {successful}/{len(lead_ids)} leads processed successfully")

        return results

    def list_leads(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        List leads from CRM.

        Args:
            status: Optional status filter

        Returns:
            List of leads
        """
        return self.crm.list_leads(status=status)


# Run workflow if executed directly
if __name__ == "__main__":
    print("\n" + "="*70)
    print("SalesAgent End-to-End Workflow Test")
    print("="*70)

    # Initialize agent
    agent = SalesAgent()

    # Test 1: List available leads
    print("\n[Test 1: List Available Leads]")
    leads = agent.list_leads()
    print(f"✅ Found {len(leads)} leads in CRM")

    # Test 2: Process single lead
    print("\n[Test 2: Process Single Lead]")
    result = agent.process_lead("lead_123")
    print(f"✅ Lead processing result: {result['recommendation']}")

    # Test 3: Batch process multiple leads
    print("\n[Test 3: Batch Process Multiple Leads]")
    results = agent.process_leads_batch(["lead_123", "lead_456", "lead_789"])
    for r in results:
        if r.get("status") == "success":
            print(f"  ✅ {r['lead_name']}: {r['recommendation']} (Score: {r['score']:.0f}/100)")

    print("\n" + "="*70)
    print("All workflow tests completed successfully!")
    print("="*70 + "\n")
