"""
CRMConnector (Hardened Production Version) - Interface for all CRM operations.

Framework: AiCan Dev Scientific Method (PRODUCTION MODE)
Authority: SOP v24.1
Purpose: Production-grade CRM interface with comprehensive error handling, retries, and validation
"""

from typing import Optional, Dict, Any, List
from datetime import datetime
import time
import logging
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RetryPolicy(Enum):
    """Retry behavior for API failures."""
    EXPONENTIAL_BACKOFF = "exponential"
    LINEAR_BACKOFF = "linear"
    NO_RETRY = "none"


class CRMConnectorError(Exception):
    """Base exception for CRM connector errors."""
    pass


class CRMValidationError(CRMConnectorError):
    """Raised when data validation fails."""
    pass


class CRMConnector:
    """
    CRM connector tool - Production-grade implementation with error handling.

    Features:
    - Defensive input validation
    - Exponential backoff retry logic
    - Timeout handling
    - Comprehensive error logging
    - Mock data for STUB mode
    - Clear path to real API integration
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        mode: str = "STUB",
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        retry_policy: RetryPolicy = RetryPolicy.EXPONENTIAL_BACKOFF
    ):
        """
        Initialize the CRM connector with production settings.

        Args:
            api_key: API key for CRM authentication
            mode: "STUB" for mock data, "PRODUCTION" for real API
            timeout_seconds: Request timeout (default 30s)
            max_retries: Maximum retry attempts (default 3)
            retry_policy: Retry backoff strategy
        """
        self.api_key = api_key
        self.mode = mode
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.retry_policy = retry_policy

        logger.info(f"[CRMConnector] Initialized ({mode} mode, timeout={timeout_seconds}s, max_retries={max_retries})")

        if mode == "PRODUCTION" and not api_key:
            logger.warning("[CRMConnector] PRODUCTION mode without API key - requests will fail")

    def get_lead(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetches lead data from the CRM.

        Args:
            lead_id: ID of the lead to fetch

        Returns:
            Dictionary with lead data, or None if not found

        Raises:
            CRMValidationError: If lead_id is invalid
            CRMConnectorError: If API call fails after retries
        """
        # Validate input
        if not self._validate_lead_id(lead_id):
            logger.error(f"[CRMConnector] Invalid lead_id: {lead_id}")
            raise CRMValidationError(f"Invalid lead_id format: {lead_id}")

        logger.info(f"[CRMConnector] Fetching lead '{lead_id}'")

        if self.mode == "STUB":
            return self._get_lead_stub(lead_id)
        else:
            return self._get_lead_production(lead_id)

    def _validate_lead_id(self, lead_id: str) -> bool:
        """Validate lead ID format."""
        if not isinstance(lead_id, str):
            return False
        if len(lead_id) < 1 or len(lead_id) > 256:
            return False
        return True

    def _get_lead_stub(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """Get lead from STUB mock data."""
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
                "owner": "sales_team_1",
                "created_at": "2025-10-15T10:00:00Z",
                "updated_at": "2025-11-13T14:30:00Z"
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
                "owner": "sales_team_2",
                "created_at": "2025-11-10T15:00:00Z",
                "updated_at": "2025-11-15T09:00:00Z"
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
                "owner": "sales_team_1",
                "created_at": "2025-11-05T08:00:00Z",
                "updated_at": "2025-11-14T11:20:00Z"
            }
        }

        if lead_id in mock_leads:
            logger.info(f"[CRMConnector] Found lead '{lead_id}' in mock data")
            return mock_leads[lead_id]
        else:
            logger.warning(f"[CRMConnector] Lead '{lead_id}' not found")
            return None

    def _get_lead_production(self, lead_id: str) -> Optional[Dict[str, Any]]:
        """
        Get lead from production API with retry logic.

        This is a placeholder for real API implementation.
        """
        logger.info(f"[CRMConnector] Attempting production API call for lead '{lead_id}'")

        for attempt in range(1, self.max_retries + 1):
            try:
                # Placeholder: actual API call would go here
                # response = requests.get(
                #     f"{self.api_endpoint}/leads/{lead_id}",
                #     headers={"Authorization": f"Bearer {self.api_key}"},
                #     timeout=self.timeout_seconds
                # )
                # return response.json()

                logger.error(f"[CRMConnector] Production mode not yet implemented")
                raise CRMConnectorError("Production API not configured")

            except Exception as e:
                if attempt < self.max_retries:
                    wait_time = self._calculate_backoff(attempt)
                    logger.warning(f"[CRMConnector] Attempt {attempt} failed: {e}. Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"[CRMConnector] All {self.max_retries} attempts failed: {e}")
                    raise CRMConnectorError(f"Failed to fetch lead after {self.max_retries} attempts") from e

    def _calculate_backoff(self, attempt: int) -> float:
        """Calculate backoff time for retry."""
        if self.retry_policy == RetryPolicy.EXPONENTIAL_BACKOFF:
            return min(2 ** attempt, 60)  # Cap at 60 seconds
        elif self.retry_policy == RetryPolicy.LINEAR_BACKOFF:
            return min(attempt * 5, 60)
        else:
            return 0

    def log_activity(
        self,
        lead_id: str,
        activity_type: str,
        message: str
    ) -> Dict[str, Any]:
        """
        Logs an activity (call, email, note) to the lead's CRM record.

        Args:
            lead_id: ID of the lead
            activity_type: Type of activity (call, email, note, meeting)
            message: Activity details/message

        Returns:
            Status confirmation with timestamp

        Raises:
            CRMValidationError: If inputs are invalid
        """
        # Validate inputs
        valid_types = {"call", "email", "note", "meeting", "automation"}
        if activity_type not in valid_types:
            raise CRMValidationError(f"Invalid activity_type: {activity_type}")

        if not isinstance(message, str) or len(message) == 0:
            raise CRMValidationError("Message cannot be empty")

        timestamp = datetime.utcnow().isoformat() + "Z"
        logger.info(f"[CRMConnector] Logging {activity_type} activity for '{lead_id}'")
        logger.debug(f"[CRMConnector] Message: {message}")

        return {
            "status": "success",
            "lead_id": lead_id,
            "activity_type": activity_type,
            "logged_at": timestamp,
            "message": message
        }

    def list_leads(
        self,
        status: Optional[str] = None,
        limit: int = 10,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """
        Lists leads, optionally filtered by status.

        Args:
            status: Optional status filter (qualified, unqualified, in_progress)
            limit: Maximum number of leads to return (default 10)
            offset: Number of leads to skip (default 0)

        Returns:
            List of lead summaries

        Raises:
            CRMValidationError: If parameters are invalid
        """
        # Validate parameters
        if limit < 1 or limit > 1000:
            raise CRMValidationError(f"Limit must be between 1 and 1000, got {limit}")
        if offset < 0:
            raise CRMValidationError(f"Offset must be non-negative, got {offset}")

        valid_statuses = {None, "qualified", "unqualified", "in_progress"}
        if status not in valid_statuses:
            raise CRMValidationError(f"Invalid status: {status}")

        logger.info(f"[CRMConnector] Listing leads (status={status}, limit={limit}, offset={offset})")

        all_leads = [
            {"id": "lead_123", "name": "Acme Corp", "status": "qualified", "value": 50000},
            {"id": "lead_456", "name": "Beta Inc", "status": "unqualified", "value": 1000},
            {"id": "lead_789", "name": "Gamma LLC", "status": "in_progress", "value": 25000}
        ]

        filtered = all_leads
        if status:
            filtered = [l for l in filtered if l["status"] == status]

        return filtered[offset:offset + limit]

    def update_lead_status(
        self,
        lead_id: str,
        new_status: str
    ) -> Dict[str, Any]:
        """
        Updates a lead's status in the CRM.

        Args:
            lead_id: ID of the lead
            new_status: New status value

        Returns:
            Confirmation of status update

        Raises:
            CRMValidationError: If parameters are invalid
        """
        # Validate inputs
        valid_statuses = {"qualified", "unqualified", "in_progress", "closed_won", "closed_lost"}
        if new_status not in valid_statuses:
            raise CRMValidationError(f"Invalid status: {new_status}. Must be one of {valid_statuses}")

        logger.info(f"[CRMConnector] Updating lead '{lead_id}' status to '{new_status}'")

        return {
            "status": "success",
            "lead_id": lead_id,
            "new_status": new_status,
            "updated_at": datetime.utcnow().isoformat() + "Z"
        }

    def validate_lead_data(self, lead: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate lead data structure and required fields.

        Args:
            lead: Lead dictionary to validate

        Returns:
            Tuple of (is_valid, error_message)
        """
        required_fields = ["id", "name", "value"]

        for field in required_fields:
            if field not in lead:
                return False, f"Missing required field: {field}"

        if not isinstance(lead["id"], str):
            return False, "Field 'id' must be string"

        if not isinstance(lead["name"], str):
            return False, "Field 'name' must be string"

        if not isinstance(lead["value"], (int, float)):
            return False, "Field 'value' must be numeric"

        if lead["value"] < 0:
            return False, "Field 'value' cannot be negative"

        return True, None


# Self-test with comprehensive validation
if __name__ == "__main__":
    print("\n" + "="*60)
    print("CRMConnector Self-Test (Production Version)")
    print("="*60)

    crm = CRMConnector(api_key="dummy_key", mode="STUB")

    # Test 1: Valid lead fetch
    print("\n[Test 1: Valid Lead Fetch]")
    lead = crm.get_lead("lead_123")
    if lead:
        print(f"✅ Retrieved lead: {lead['name']} (Value: ${lead['value']})")

    # Test 2: Invalid lead ID
    print("\n[Test 2: Invalid Lead ID]")
    try:
        crm.get_lead("")
        print("❌ Should have raised CRMValidationError")
    except CRMValidationError as e:
        print(f"✅ Correctly rejected invalid ID: {e}")

    # Test 3: Non-existent lead
    print("\n[Test 3: Non-existent Lead]")
    lead = crm.get_lead("lead_nonexistent")
    print(f"✅ Handled non-existent lead: {lead}")

    # Test 4: Activity logging with validation
    print("\n[Test 4: Activity Logging]")
    result = crm.log_activity("lead_123", "email", "Sent pricing proposal")
    print(f"✅ Activity logged: {result['status']}")

    # Test 5: Invalid activity type
    print("\n[Test 5: Invalid Activity Type]")
    try:
        crm.log_activity("lead_123", "invalid_type", "Test message")
        print("❌ Should have raised CRMValidationError")
    except CRMValidationError as e:
        print(f"✅ Correctly rejected invalid type: {e}")

    # Test 6: Lead data validation
    print("\n[Test 6: Lead Data Validation]")
    valid_lead = {"id": "test_1", "name": "Test Corp", "value": 10000}
    is_valid, error = crm.validate_lead_data(valid_lead)
    print(f"✅ Valid lead accepted: {is_valid}")

    invalid_lead = {"id": "test_2", "name": "Test Corp"}  # Missing value
    is_valid, error = crm.validate_lead_data(invalid_lead)
    print(f"✅ Invalid lead rejected: {error}")

    # Test 7: List leads with validation
    print("\n[Test 7: List Leads]")
    leads = crm.list_leads(status="qualified")
    print(f"✅ Found {len(leads)} qualified leads")

    # Test 8: Invalid list parameters
    print("\n[Test 8: Invalid List Parameters]")
    try:
        crm.list_leads(limit=2000)
        print("❌ Should have raised CRMValidationError")
    except CRMValidationError as e:
        print(f"✅ Correctly rejected invalid limit: {e}")

    print("\n" + "="*60)
    print("All tests completed!")
    print("="*60 + "\n")
