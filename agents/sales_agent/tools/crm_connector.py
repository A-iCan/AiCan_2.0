"""
CRMConnector Tool: Mock CRM Integration

Provides test data for the SalesAgent workflow.
In production, this would integrate with:
- Salesforce (via REST API)
- HubSpot (via API v3)
- Pipedrive, Close.io, etc.

This stub returns realistic mock data for testing the agent's decision logic.
"""

from dataclasses import dataclass
from typing import Dict, List, Any, Optional
from datetime import datetime


@dataclass
class Lead:
    """Lead data structure matching CRM schema"""
    id: str
    company: str
    contact_name: str
    email: str
    role: str
    interest: str
    budget: float
    timeline: str
    source: str
    created_at: str


class CRMConnector:
    """
    Mock CRM connector providing test data.

    In production, this would:
    - Authenticate with CRM API (OAuth2)
    - Query leads matching criteria
    - Update lead status/notes
    - Create tasks/opportunities
    """

    def __init__(self, api_key: Optional[str] = None, crm_type: str = "salesforce"):
        """
        Initialize CRM connector.

        Args:
            api_key: CRM API key (unused in stub)
            crm_type: Type of CRM (salesforce, hubspot, etc.)
        """
        self.api_key = api_key
        self.crm_type = crm_type
        self._mock_leads = self._generate_mock_leads()

        print(f"[CRMConnector] Initialized (Mock Mode: {crm_type})")
        print(f"[CRMConnector] Mock database contains {len(self._mock_leads)} test leads")

    def _generate_mock_leads(self) -> List[Lead]:
        """Generate realistic mock leads for testing"""
        return [
            Lead(
                id="lead_001_hot",
                company="Acme Corp",
                contact_name="Jane Smith",
                email="jane.smith@acme.com",
                role="VP Sales",
                interest="Need urgent pricing quote for premium_tier. Want to purchase this week.",
                budget=10000.0,
                timeline="1 week",
                source="website_demo_request",
                created_at=datetime.now().isoformat()
            ),
            Lead(
                id="lead_002_warm",
                company="TechStart Inc",
                contact_name="Bob Johnson",
                email="bob@techstart.io",
                role="Product Manager",
                interest="Interested in learning about your pricing options for our team.",
                budget=5000.0,
                timeline="1 month",
                source="content_download",
                created_at=datetime.now().isoformat()
            ),
            Lead(
                id="lead_003_cold",
                company="Small Business LLC",
                contact_name="Alice Brown",
                email="alice@smallbiz.com",
                role="Owner",
                interest="Just browsing your website to learn more.",
                budget=500.0,
                timeline="6 months",
                source="organic_search",
                created_at=datetime.now().isoformat()
            ),
            Lead(
                id="lead_004_enterprise",
                company="Global Enterprise Inc",
                contact_name="Dr. Michael Chen",
                email="m.chen@globalent.com",
                role="Chief Technology Officer",
                interest="CEO asked me to get enterprise_tier pricing and proposal ASAP for Q1 contract.",
                budget=50000.0,
                timeline="2 weeks",
                source="sales_referral",
                created_at=datetime.now().isoformat()
            ),
        ]

    def fetch_leads(
        self,
        status: str = "new",
        limit: int = 10,
        min_score: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Fetch leads from CRM.

        Args:
            status: Lead status filter (new, contacted, qualified, etc.)
            limit: Maximum number of leads to return
            min_score: Minimum lead score threshold (optional)

        Returns:
            List of lead dictionaries
        """
        print(f"[CRMConnector] Fetching leads (status={status}, limit={limit})")

        # In production: API call to CRM
        # For stub: return mock data
        leads = []
        for lead_obj in self._mock_leads[:limit]:
            lead_dict = {
                "id": lead_obj.id,
                "company": lead_obj.company,
                "contact_name": lead_obj.contact_name,
                "email": lead_obj.email,
                "role": lead_obj.role,
                "interest": lead_obj.interest,
                "budget": lead_obj.budget,
                "timeline": lead_obj.timeline,
                "source": lead_obj.source,
                "created_at": lead_obj.created_at
            }
            leads.append(lead_dict)

        print(f"[CRMConnector] Fetched {len(leads)} leads")
        return leads

    def get_lead(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific lead by ID"""
        print(f"[CRMConnector] Fetching lead {lead_id}")

        for lead_obj in self._mock_leads:
            if lead_obj.id == lead_id:
                return {
                    "id": lead_obj.id,
                    "company": lead_obj.company,
                    "contact_name": lead_obj.contact_name,
                    "email": lead_obj.email,
                    "role": lead_obj.role,
                    "interest": lead_obj.interest,
                    "budget": lead_obj.budget,
                    "timeline": lead_obj.timeline,
                    "source": lead_obj.source,
                    "created_at": lead_obj.created_at
                }

        print(f"[CRMConnector] Lead {lead_id} not found")
        return None

    def update_lead(self, lead_id: str, updates: Dict[str, Any]) -> bool:
        """
        Update lead in CRM.

        Args:
            lead_id: Lead ID to update
            updates: Dictionary of fields to update

        Returns:
            True if successful, False otherwise
        """
        print(f"[CRMConnector] Updating lead {lead_id} with {len(updates)} fields")

        # In production: API call to update CRM record
        # For stub: just log it
        for field, value in updates.items():
            print(f"[CRMConnector]   {field} = {value}")

        print(f"[CRMConnector] ✅ Lead {lead_id} updated successfully (mock)")
        return True

    def create_task(
        self,
        lead_id: str,
        task_type: str,
        description: str,
        due_date: Optional[str] = None
    ) -> str:
        """
        Create a task/activity in CRM.

        Args:
            lead_id: Associated lead ID
            task_type: Type of task (call, email, meeting, etc.)
            description: Task description
            due_date: Due date (ISO format)

        Returns:
            Task ID
        """
        task_id = f"task_{lead_id}_{task_type}"
        print(f"[CRMConnector] Creating task: {task_id}")
        print(f"[CRMConnector]   Type: {task_type}")
        print(f"[CRMConnector]   Description: {description}")
        print(f"[CRMConnector]   Due: {due_date or 'ASAP'}")
        print(f"[CRMConnector] ✅ Task created successfully (mock)")

        return task_id


# Self-test block
if __name__ == "__main__":
    print("=" * 70)
    print("CRMConnector Self-Test")
    print("=" * 70)

    connector = CRMConnector()

    print("\n[Test 1: Fetch All Leads]")
    leads = connector.fetch_leads(status="new", limit=10)
    assert len(leads) > 0, "Should return at least one lead"
    print(f"✅ Fetched {len(leads)} leads")

    print("\n[Test 2: Get Specific Lead]")
    lead = connector.get_lead("lead_001_hot")
    assert lead is not None, "Should find lead_001_hot"
    assert lead['interest'] == "Need urgent pricing quote for premium_tier. Want to purchase this week."
    print(f"✅ Retrieved lead: {lead['company']} ({lead['role']})")
    print(f"   Interest: {lead['interest']}")

    print("\n[Test 3: Update Lead]")
    success = connector.update_lead(
        "lead_001_hot",
        {
            "status": "qualified",
            "score": 95.0,
            "notes": "High-value hot lead - immediate follow-up required"
        }
    )
    assert success, "Update should succeed"

    print("\n[Test 4: Create Task]")
    task_id = connector.create_task(
        lead_id="lead_001_hot",
        task_type="email",
        description="Send pricing proposal",
        due_date="2025-11-16T12:00:00Z"
    )
    assert task_id is not None, "Task creation should return ID"
    print(f"✅ Task created: {task_id}")

    print("\n" + "=" * 70)
    print("✅ All CRMConnector tests PASSED!")
    print("=" * 70)
