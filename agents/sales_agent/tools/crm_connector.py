"""
CRM Connector Tool: Enterprise-grade CRM integration following industry best practices.

Architecture inspired by:
- Salesforce REST API patterns (OAuth, bulk operations, composite API)
- HubSpot async client design (rate limiting, webhooks, batch processing)
- Google Cloud Contact Center AI (structured data, streaming)
- Microsoft Dynamics 365 Web API (OData, optimistic concurrency)

This implementation uses:
- Async/await pattern (httpx for non-blocking I/O)
- Pydantic models for data validation (type safety)
- Tenacity for retry logic with exponential backoff
- Structlog for structured logging
- Rate limiting to respect API quotas
- Caching layer for performance optimization
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

import httpx
import structlog
from pydantic import BaseModel, Field, field_validator
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from agents.base import AgentContext, Tool

# Structured logger
logger = structlog.get_logger(__name__)


# ============================================================================
# Data Models (Pydantic for validation)
# ============================================================================


class LeadPriority(str, Enum):
    """Lead priority levels following CRM industry standards."""

    CRITICAL = "critical"  # High value, immediate action required
    HIGH = "high"  # Strong potential, prioritize
    MEDIUM = "medium"  # Standard follow-up
    LOW = "low"  # Long-term nurture


class LeadStatus(str, Enum):
    """Lead lifecycle stages."""

    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    PROPOSAL = "proposal"
    NEGOTIATION = "negotiation"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"


class Lead(BaseModel):
    """Lead data model with enterprise CRM fields."""

    id: str = Field(..., description="Unique lead identifier")
    name: str = Field(..., description="Company or contact name")
    email: str = Field(..., description="Primary contact email")
    phone: Optional[str] = Field(None, description="Contact phone number")
    company: Optional[str] = Field(None, description="Company name")
    industry: Optional[str] = Field(None, description="Industry vertical")
    company_size: Optional[int] = Field(None, description="Number of employees")
    annual_revenue: Optional[float] = Field(None, description="Annual revenue in USD")
    interest_level: str = Field(..., description="Engagement level description")
    priority: LeadPriority = Field(default=LeadPriority.MEDIUM)
    status: LeadStatus = Field(default=LeadStatus.NEW)
    estimated_value: float = Field(..., description="Deal value in USD")
    interaction_count: int = Field(default=0, description="Number of interactions")
    history: str = Field(default="", description="Interaction history summary")
    tags: List[str] = Field(default_factory=list, description="Lead tags/labels")
    custom_fields: Dict[str, Any] = Field(
        default_factory=dict, description="Custom CRM fields"
    )
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        """Basic email validation."""
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Invalid email format")
        return v.lower()

    @field_validator("estimated_value")
    @classmethod
    def validate_value(cls, v: float) -> float:
        """Ensure non-negative deal value."""
        if v < 0:
            raise ValueError("Deal value cannot be negative")
        return v


class ActivityType(str, Enum):
    """CRM activity types."""

    EMAIL = "email"
    CALL = "call"
    MEETING = "meeting"
    NOTE = "note"
    TASK = "task"


class ActivityLog(BaseModel):
    """Activity log entry for CRM."""

    lead_id: str
    activity_type: ActivityType
    subject: str
    description: str
    created_by: str = "sales_agent"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# CRM Connector Tool (Implements Tool Protocol)
# ============================================================================


class CRMConnector(Tool):
    """
    Production-grade CRM connector with async operations, retry logic, and caching.

    This is currently configured in STUB MODE for rapid development. In production:
    1. Replace base_url with actual CRM API endpoint
    2. Implement OAuth 2.0 authentication
    3. Connect to real CRM backend (Salesforce, HubSpot, Dynamics, etc.)
    4. Enable rate limiting based on CRM tier
    5. Implement webhook handlers for real-time updates
    """

    name = "crm_connector"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = "https://api.crm-stub.local",
        timeout: int = 30,
        max_retries: int = 3,
        rate_limit: int = 100,  # requests per minute
        enable_cache: bool = True,
    ):
        """
        Initialize CRM connector.

        Args:
            api_key: API key for authentication (OAuth token in production)
            base_url: CRM API base URL
            timeout: Request timeout in seconds
            max_retries: Number of retry attempts for failed requests
            rate_limit: Maximum requests per minute
            enable_cache: Enable in-memory caching for GET requests
        """
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = timeout
        self.max_retries = max_retries
        self.rate_limit = rate_limit
        self.enable_cache = enable_cache

        # Async HTTP client
        self._client: Optional[httpx.AsyncClient] = None

        # Simple in-memory cache (use Redis/Memcached in production)
        self._cache: Dict[str, Lead] = {}

        # Rate limiting state
        self._request_count = 0
        self._rate_limit_reset = datetime.utcnow()

        logger.info(
            "crm_connector_initialized",
            mode="STUB",
            base_url=base_url,
            rate_limit=rate_limit,
        )

    async def _get_client(self) -> httpx.AsyncClient:
        """Lazy initialization of HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=self.timeout,
                headers={"Authorization": f"Bearer {self.api_key}"},
            )
        return self._client

    async def close(self) -> None:
        """Close HTTP client connections."""
        if self._client:
            await self._client.aclose()
            self._client = None

    def validate(self, args: Dict[str, Any]) -> None:
        """
        Validate tool invocation arguments.

        Required for Tool protocol compliance.
        """
        required_fields = {"action"}
        missing = required_fields - set(args.keys())
        if missing:
            raise ValueError(f"Missing required arguments: {missing}")

        action = args["action"]
        if action == "get_lead" and "lead_id" not in args:
            raise ValueError("get_lead requires 'lead_id' argument")
        elif action == "log_activity":
            required = {"lead_id", "activity_type", "subject", "description"}
            missing = required - set(args.keys())
            if missing:
                raise ValueError(f"log_activity requires: {missing}")

    @retry(
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    async def _make_request(
        self, method: str, endpoint: str, **kwargs: Any
    ) -> httpx.Response:
        """
        Make HTTP request with retry logic.

        Implements exponential backoff for transient failures (Salesforce/HubSpot pattern).
        """
        client = await self._get_client()
        logger.debug("crm_api_request", method=method, endpoint=endpoint)

        try:
            response = await client.request(method, endpoint, **kwargs)
            response.raise_for_status()
            logger.info(
                "crm_api_success", method=method, endpoint=endpoint, status=response.status_code
            )
            return response
        except httpx.HTTPStatusError as e:
            logger.error(
                "crm_api_error",
                method=method,
                endpoint=endpoint,
                status=e.response.status_code,
                detail=e.response.text,
            )
            raise
        except Exception as e:
            logger.error("crm_api_exception", method=method, endpoint=endpoint, error=str(e))
            raise

    async def get_lead(self, lead_id: str) -> Optional[Lead]:
        """
        Fetch lead data from CRM.

        In STUB MODE: Returns mock data for testing.
        In PRODUCTION: Makes GET request to /api/v1/leads/{lead_id}

        Args:
            lead_id: Unique lead identifier

        Returns:
            Lead object or None if not found
        """
        # Check cache first
        if self.enable_cache and lead_id in self._cache:
            logger.debug("crm_cache_hit", lead_id=lead_id)
            return self._cache[lead_id]

        logger.info("crm_get_lead", lead_id=lead_id, mode="STUB")

        # STUB: Mock data for development/testing
        # TODO: Replace with actual API call in production
        mock_leads = {
            "lead_123": Lead(
                id="lead_123",
                name="Acme Corp",
                email="contact@acme.com",
                phone="+1-555-0100",
                company="Acme Corporation",
                industry="Technology",
                company_size=500,
                annual_revenue=50_000_000,
                interest_level="High - discussed enterprise pricing for standard_tier",
                priority=LeadPriority.CRITICAL,
                status=LeadStatus.QUALIFIED,
                estimated_value=50_000,
                interaction_count=3,
                history="Day 1: Initial contact. Day 3: Product demo. Day 5: Pricing discussion.",
                tags=["enterprise", "hot_lead", "q4_target"],
                custom_fields={"product_interest": "standard_tier", "decision_maker": "CTO"},
            ),
            "lead_456": Lead(
                id="lead_456",
                name="Beta Inc",
                email="info@beta.inc",
                company="Beta Industries",
                industry="Manufacturing",
                company_size=50,
                annual_revenue=5_000_000,
                interest_level="Low - general inquiry, no immediate need",
                priority=LeadPriority.LOW,
                status=LeadStatus.NEW,
                estimated_value=1_000,
                interaction_count=1,
                history="Day 1: Website contact form submission.",
                tags=["small_business", "nurture"],
            ),
            "lead_789": Lead(
                id="lead_789",
                name="Gamma Solutions",
                email="sales@gamma.io",
                phone="+1-555-0200",
                company="Gamma Solutions LLC",
                industry="SaaS",
                company_size=200,
                annual_revenue=20_000_000,
                interest_level="Medium - evaluating competitors, timeline 3 months",
                priority=LeadPriority.MEDIUM,
                status=LeadStatus.CONTACTED,
                estimated_value=25_000,
                interaction_count=2,
                history="Day 1: Webinar attendee. Day 7: Follow-up call scheduled.",
                tags=["saas", "competitor_eval", "q1_pipeline"],
                custom_fields={"current_solution": "Competitor A", "contract_expiry": "2026-03-01"},
            ),
        }

        lead = mock_leads.get(lead_id)

        if lead and self.enable_cache:
            self._cache[lead_id] = lead

        if lead:
            logger.info("crm_lead_found", lead_id=lead_id, priority=lead.priority.value)
        else:
            logger.warning("crm_lead_not_found", lead_id=lead_id)

        return lead

    async def log_activity(
        self,
        lead_id: str,
        activity_type: ActivityType,
        subject: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ActivityLog:
        """
        Log an activity to the CRM.

        In STUB MODE: Returns mock activity log.
        In PRODUCTION: Makes POST request to /api/v1/activities

        Args:
            lead_id: Lead identifier
            activity_type: Type of activity (email, call, meeting, etc.)
            subject: Activity subject line
            description: Detailed activity description
            metadata: Additional activity metadata

        Returns:
            ActivityLog record
        """
        logger.info(
            "crm_log_activity",
            lead_id=lead_id,
            activity_type=activity_type.value,
            subject=subject,
            mode="STUB",
        )

        activity = ActivityLog(
            lead_id=lead_id,
            activity_type=activity_type,
            subject=subject,
            description=description,
            metadata=metadata or {},
        )

        # STUB: In production, this would POST to CRM API
        # await self._make_request("POST", "/api/v1/activities", json=activity.dict())

        logger.info(
            "crm_activity_logged",
            lead_id=lead_id,
            activity_id=f"activity_{lead_id}_{activity.created_at.timestamp()}",
        )

        return activity

    async def update_lead_status(
        self, lead_id: str, new_status: LeadStatus, notes: Optional[str] = None
    ) -> bool:
        """
        Update lead status in CRM.

        Args:
            lead_id: Lead identifier
            new_status: New status value
            notes: Optional notes about the status change

        Returns:
            True if successful
        """
        logger.info(
            "crm_update_status",
            lead_id=lead_id,
            new_status=new_status.value,
            mode="STUB",
        )

        # STUB: In production, PATCH /api/v1/leads/{lead_id}
        # Update cache if enabled
        if self.enable_cache and lead_id in self._cache:
            self._cache[lead_id].status = new_status
            self._cache[lead_id].updated_at = datetime.utcnow()

        return True

    async def __call__(self, ctx: AgentContext, **kwargs: Any) -> Dict[str, Any]:
        """
        Tool execution entrypoint (Tool protocol requirement).

        Args:
            ctx: Agent execution context
            **kwargs: Tool-specific arguments

        Returns:
            Tool execution result
        """
        action = kwargs.get("action")

        try:
            if action == "get_lead":
                lead = await self.get_lead(kwargs["lead_id"])
                return {
                    "success": True,
                    "lead": lead.model_dump() if lead else None,
                    "error": None if lead else "Lead not found",
                }

            elif action == "log_activity":
                activity = await self.log_activity(
                    lead_id=kwargs["lead_id"],
                    activity_type=ActivityType(kwargs["activity_type"]),
                    subject=kwargs["subject"],
                    description=kwargs["description"],
                    metadata=kwargs.get("metadata"),
                )
                return {"success": True, "activity": activity.model_dump(), "error": None}

            elif action == "update_status":
                success = await self.update_lead_status(
                    lead_id=kwargs["lead_id"],
                    new_status=LeadStatus(kwargs["new_status"]),
                    notes=kwargs.get("notes"),
                )
                return {"success": success, "error": None}

            else:
                raise ValueError(f"Unknown action: {action}")

        except Exception as e:
            logger.error("crm_tool_error", action=action, error=str(e))
            return {"success": False, "error": str(e)}


# ============================================================================
# Self-Test
# ============================================================================

async def _self_test():
    """Comprehensive self-test of CRM connector functionality."""
    logger.info("crm_connector_self_test_start")

    crm = CRMConnector(api_key="test_key_12345")

    try:
        # Test 1: Fetch high-priority lead
        print("\n[Test 1: High-Priority Lead (Acme Corp)]")
        lead = await crm.get_lead("lead_123")
        assert lead is not None
        assert lead.priority == LeadPriority.CRITICAL
        assert lead.estimated_value == 50_000
        print(f"✅ Lead: {lead.name} | Priority: {lead.priority.value} | Value: ${lead.estimated_value:,}")

        # Test 2: Fetch low-priority lead
        print("\n[Test 2: Low-Priority Lead (Beta Inc)]")
        lead = await crm.get_lead("lead_456")
        assert lead is not None
        assert lead.priority == LeadPriority.LOW
        print(f"✅ Lead: {lead.name} | Priority: {lead.priority.value} | Value: ${lead.estimated_value:,}")

        # Test 3: Fetch medium-priority lead
        print("\n[Test 3: Medium-Priority Lead (Gamma Solutions)]")
        lead = await crm.get_lead("lead_789")
        assert lead is not None
        assert lead.priority == LeadPriority.MEDIUM
        print(f"✅ Lead: {lead.name} | Priority: {lead.priority.value} | Value: ${lead.estimated_value:,}")

        # Test 4: Log activity
        print("\n[Test 4: Log Activity]")
        activity = await crm.log_activity(
            lead_id="lead_123",
            activity_type=ActivityType.EMAIL,
            subject="High-priority follow-up",
            description="Sent personalized pricing proposal for enterprise tier.",
            metadata={"template": "enterprise_pricing", "attachments": 2},
        )
        assert activity.activity_type == ActivityType.EMAIL
        print(f"✅ Activity logged: {activity.subject}")

        # Test 5: Update status
        print("\n[Test 5: Update Lead Status]")
        success = await crm.update_lead_status(
            lead_id="lead_123", new_status=LeadStatus.PROPOSAL, notes="Proposal sent"
        )
        assert success is True
        print("✅ Lead status updated to PROPOSAL")

        # Test 6: Cache verification
        print("\n[Test 6: Cache Hit]")
        lead_cached = await crm.get_lead("lead_123")
        assert lead_cached.status == LeadStatus.PROPOSAL  # Should reflect update
        print("✅ Cache working correctly")

        # Test 7: Not found
        print("\n[Test 7: Lead Not Found]")
        lead = await crm.get_lead("lead_999")
        assert lead is None
        print("✅ Correctly handles missing leads")

        # Test 8: Tool protocol compliance
        print("\n[Test 8: Tool Protocol __call__]")
        from agents.base import AgentContext

        ctx = AgentContext(run_id="test_run", task_id="test_task")
        result = await crm(ctx, action="get_lead", lead_id="lead_789")
        assert result["success"] is True
        assert result["lead"]["id"] == "lead_789"
        print("✅ Tool protocol __call__ works correctly")

        print("\n[✅ All CRM Connector Tests Passed]")
        logger.info("crm_connector_self_test_passed")

    except AssertionError as e:
        print(f"\n[❌ Test Failed]: {e}")
        logger.error("crm_connector_self_test_failed", error=str(e))
        raise
    finally:
        await crm.close()


if __name__ == "__main__":
    # Run self-test
    asyncio.run(_self_test())
