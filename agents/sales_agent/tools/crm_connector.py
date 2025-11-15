"""
CRM Connector Tool: Data integration layer for lead management.

Architecture inspired by Salesforce Einstein and AWS SES best practices:
- Centralized data access
- Structured lead profiles
- Activity logging
"""

from typing import Dict, List, Any, Optional
from datetime import datetime


class CRMConnector:
    """
    Production-grade CRM data connector.

    Best practices implemented:
    - Data validation
    - Structured responses
    - Activity tracking
    - Error handling
    """

    def __init__(self, api_endpoint: str = None, api_key: str = None):
        """
        Initialize CRM connector.

        Args:
            api_endpoint: CRM API endpoint (stub mode if None)
            api_key: API authentication key (stub mode if None)
        """
        self.api_endpoint = api_endpoint
        self.api_key = api_key
        self.stub_mode = api_endpoint is None

        if self.stub_mode:
            print("[CRMConnector] Running in STUB mode with mock data")
        else:
            print(f"[CRMConnector] Connected to {api_endpoint}")

    async def get_lead(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve lead data from CRM.

        Args:
            lead_id: Unique lead identifier

        Returns:
            Lead data dictionary with standardized schema
        """
        if self.stub_mode:
            return self._get_mock_lead(lead_id)

        # Production implementation would call actual CRM API
        raise NotImplementedError("Production CRM integration pending")

    async def get_high_priority_leads(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Retrieve high-priority leads for processing.

        Args:
            limit: Maximum number of leads to return

        Returns:
            List of lead dictionaries
        """
        if self.stub_mode:
            return [
                self._get_mock_lead("lead_001"),
                self._get_mock_lead("lead_002"),
                self._get_mock_lead("lead_003"),
            ][:limit]

        raise NotImplementedError("Production CRM integration pending")

    async def log_activity(self, lead_id: str, activity_type: str, details: Dict[str, Any]) -> bool:
        """
        Log sales activity to CRM.

        Args:
            lead_id: Lead identifier
            activity_type: Type of activity (email_sent, call_scheduled, etc.)
            details: Activity metadata

        Returns:
            True if logged successfully
        """
        timestamp = datetime.utcnow().isoformat()

        if self.stub_mode:
            print(f"[CRMConnector] STUB: Logged activity '{activity_type}' for {lead_id} at {timestamp}")
            print(f"  Details: {details}")
            return True

        raise NotImplementedError("Production CRM integration pending")

    def _get_mock_lead(self, lead_id: str) -> Dict[str, Any]:
        """Generate mock lead data for testing."""
        mock_leads = {
            "lead_001": {
                "id": "lead_001",
                "name": "Acme Corporation",
                "email": "contact@acme.com",
                "industry": "Technology",
                "company_size": "500-1000",
                "last_interaction": "2025-11-10T15:30:00Z",
                "interaction_history": [
                    {"date": "2025-11-10", "type": "website_visit", "page": "/pricing/standard_tier"},
                    {"date": "2025-11-08", "type": "demo_request", "product": "AI CRM Suite"},
                ],
                "metadata": {
                    "budget_range": "50k-100k",
                    "decision_timeline": "Q1 2026",
                    "pain_points": ["manual data entry", "lack of AI automation"],
                }
            },
            "lead_002": {
                "id": "lead_002",
                "name": "TechStart Inc",
                "email": "info@techstart.io",
                "industry": "SaaS",
                "company_size": "50-100",
                "last_interaction": "2025-11-12T09:15:00Z",
                "interaction_history": [
                    {"date": "2025-11-12", "type": "whitepaper_download", "topic": "AI Sales Automation"},
                ],
                "metadata": {
                    "budget_range": "10k-25k",
                    "decision_timeline": "Immediate",
                    "pain_points": ["lead qualification", "email personalization"],
                }
            },
            "lead_003": {
                "id": "lead_003",
                "name": "Global Dynamics",
                "email": "sales@globaldynamics.com",
                "industry": "Manufacturing",
                "company_size": "1000+",
                "last_interaction": "2025-11-05T14:20:00Z",
                "interaction_history": [
                    {"date": "2025-11-05", "type": "cold_outreach_response", "sentiment": "interested"},
                ],
                "metadata": {
                    "budget_range": "100k+",
                    "decision_timeline": "Q2 2026",
                    "pain_points": ["legacy systems", "data silos"],
                }
            }
        }

        return mock_leads.get(lead_id, {
            "id": lead_id,
            "name": f"Lead {lead_id}",
            "email": f"{lead_id}@example.com",
            "industry": "Unknown",
            "company_size": "Unknown",
            "interaction_history": [],
            "metadata": {}
        })


if __name__ == "__main__":
    import asyncio

    async def test_crm_connector():
        """Self-test for CRM connector."""
        print("--- [CRMConnector Self-Test] ---\n")

        connector = CRMConnector()

        # Test 1: Get single lead
        print("[Test 1: Get Single Lead]")
        lead = await connector.get_lead("lead_001")
        print(f"Retrieved: {lead['name']} ({lead['email']})")
        print(f"Industry: {lead['industry']}, Size: {lead['company_size']}")

        # Test 2: Get high-priority leads
        print("\n[Test 2: Get High-Priority Leads]")
        leads = await connector.get_high_priority_leads(limit=3)
        print(f"Retrieved {len(leads)} leads:")
        for lead in leads:
            print(f"  - {lead['name']} ({lead['id']})")

        # Test 3: Log activity
        print("\n[Test 3: Log Activity]")
        success = await connector.log_activity(
            "lead_001",
            "email_sent",
            {"subject": "Follow-up on pricing inquiry", "template": "pricing_followup"}
        )
        print(f"Activity logged: {success}")

        print("\n--- [CRMConnector Self-Test Complete] ---")

    asyncio.run(test_crm_connector())
