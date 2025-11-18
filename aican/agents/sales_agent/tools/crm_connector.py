"""
CRMConnector Tool: Interface for all CRM operations.

This is a modular tool stubbed for rapid development. It allows the
SalesAgent to be tested end-to-end with mock data.

Framework: AiCan Dev Scientific Method (STUB MODE)
Authority: SOP v24.1
Purpose: Unblock agent development with realistic mock data
"""

from typing import Optional, Dict, Any
from datetime import datetime


class CRMConnector:
    """CRM connector tool for SalesAgent - STUB implementation for rapid iteration."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initializes the CRM connector.

        Args:
            api_key: API key for CRM authentication (not used in stub mode)
        """
        self.api_key = api_key
        self.mode = "STUB"
        print(f"[CRMConnector] Initialized (Stub Mode).")

    def get_lead(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetches lead data from the CRM.

        Args:
            lead_id: ID of the lead to fetch

        Returns:
            Dictionary with lead data, or None if not found
        """
        print(f"[CRMConnector] STUB: Fetching lead '{lead_id}'")

        # Mock lead data - realistic structure for testing
        mock_leads = {
            "lead_123": {
                "id": "lead_123",
                "name": "Acme Corp",
                "email": "contact@acme.com",
                "phone": "+1-555-0100",
                "company": "Acme Corporation",
                "industry": "Manufacturing",
                "interest": "High - discussed pricing for 'standard_tier'",
                "value": 50000,
                "status": "qualified",
                "history": "3 previous interactions, 1 pricing query.",
                "last_contact": "2025-11-13T14:30:00Z",
                "owner": "sales_team_1"
            },
            "lead_456": {
                "id": "lead_456",
                "name": "Beta Inc",
                "email": "info@beta.inc",
                "phone": "+1-555-0200",
                "company": "Beta Industries",
                "industry": "Technology",
                "interest": "Low - general inquiry",
                "value": 1000,
                "status": "unqualified",
                "history": "1 first-time contact.",
                "last_contact": "2025-11-15T09:00:00Z",
                "owner": "sales_team_2"
            },
            "lead_789": {
                "id": "lead_789",
                "name": "Gamma LLC",
                "email": "sales@gamma.com",
                "phone": "+1-555-0300",
                "company": "Gamma Solutions",
                "industry": "Consulting",
                "interest": "Medium - expressed interest in enterprise plan",
                "value": 25000,
                "status": "in_progress",
                "history": "2 interactions, demo scheduled for next week.",
                "last_contact": "2025-11-14T11:20:00Z",
                "owner": "sales_team_1"
            }
        }

        if lead_id in mock_leads:
            return mock_leads[lead_id]
        else:
            print(f"[CRMConnector] STUB: Lead '{lead_id}' not found in mock data.")
            return None

    def log_activity(self, lead_id: str, activity_type: str, message: str) -> Dict[str, Any]:
        """
        Logs an activity (call, email, note) to the lead's CRM record.

        Args:
            lead_id: ID of the lead
            activity_type: Type of activity (call, email, note, meeting)
            message: Activity details/message

        Returns:
            Status confirmation with timestamp
        """
        timestamp = datetime.utcnow().isoformat() + "Z"
        print(f"[CRMConnector] STUB: Logging {activity_type} activity for '{lead_id}':")
        print(f"  > {message}")
        print(f"  > Timestamp: {timestamp}")

        return {
            "status": "success",
            "lead_id": lead_id,
            "activity_type": activity_type,
            "logged_at": timestamp,
            "message": message
        }

    def list_leads(self, status: Optional[str] = None, limit: int = 10) -> list:
        """
        Lists leads, optionally filtered by status.

        Args:
            status: Optional status filter (qualified, unqualified, in_progress)
            limit: Maximum number of leads to return

        Returns:
            List of lead summaries
        """
        print(f"[CRMConnector] STUB: Listing leads (status={status}, limit={limit})")

        all_leads = [
            {"id": "lead_123", "name": "Acme Corp", "status": "qualified", "value": 50000},
            {"id": "lead_456", "name": "Beta Inc", "status": "unqualified", "value": 1000},
            {"id": "lead_789", "name": "Gamma LLC", "status": "in_progress", "value": 25000}
        ]

        if status:
            filtered = [l for l in all_leads if l["status"] == status]
        else:
            filtered = all_leads

        return filtered[:limit]

    def update_lead_status(self, lead_id: str, new_status: str) -> Dict[str, Any]:
        """
        Updates a lead's status in the CRM.

        Args:
            lead_id: ID of the lead
            new_status: New status value

        Returns:
            Confirmation of status update
        """
        print(f"[CRMConnector] STUB: Updating lead '{lead_id}' status to '{new_status}'")

        return {
            "status": "success",
            "lead_id": lead_id,
            "new_status": new_status,
            "updated_at": datetime.utcnow().isoformat() + "Z"
        }


# Self-test and validation
if __name__ == "__main__":
    print("\n" + "="*60)
    print("CRMConnector Self-Test (STUB Mode)")
    print("="*60)

    crm = CRMConnector("dummy_api_key")

    # Test 1: Fetch high-value qualified lead
    print("\n[Test 1: Fetch High-Value Lead]")
    lead = crm.get_lead("lead_123")
    if lead:
        print(f"✅ Retrieved lead: {lead['name']} (Value: ${lead['value']})")

    # Test 2: Fetch low-value lead
    print("\n[Test 2: Fetch Low-Value Lead]")
    lead = crm.get_lead("lead_456")
    if lead:
        print(f"✅ Retrieved lead: {lead['name']} (Value: ${lead['value']})")

    # Test 3: Log activity
    print("\n[Test 3: Log Activity]")
    result = crm.log_activity("lead_123", "email", "Sent pricing proposal for standard tier")
    print(f"✅ Activity logged: {result['status']}")

    # Test 4: List leads
    print("\n[Test 4: List Leads]")
    leads = crm.list_leads(status="qualified")
    print(f"✅ Found {len(leads)} qualified leads")

    # Test 5: Update status
    print("\n[Test 5: Update Lead Status]")
    result = crm.update_lead_status("lead_456", "qualified")
    print(f"✅ Status updated: {result['status']}")

    print("\n" + "="*60)
    print("All tests completed successfully!")
    print("="*60 + "\n")
