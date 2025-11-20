"""
P0 DOMAIN MODELS: LeadRecord and OpportunityRecord.
These are critical to unblock MasterTAAAgent and the Test Suite.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import uuid


@dataclass
class LeadRecord:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    email: str = ""
    company: Optional[str] = None
    status: str = "new"
    score: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class OpportunityRecord:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    lead_id: str = ""
    product_sku: str = ""
    value: float = 0.0
    probability: float = 0.5
    stage: str = "prospecting"
    created_at: datetime = field(default_factory=datetime.now)


def new_lead(email: str, company: Optional[str] = None) -> LeadRecord:
    """Factory function for simplified Lead creation."""
    return LeadRecord(email=email, company=company)

"""
Canonical domain models for AiCan agents.

All agents (TuAgent, EmailAgent, GmailProductAgent, ProductAgent, NotionIntegrationAgent,
TAA workflows) should converge on these schemas instead of ad-hoc dicts.

This ensures:
- Consistent data representation across agent boundaries
- Type safety and validation
- Clear contract for what constitutes a "lead" or "opportunity"
- Easier testing and debugging

Design principles:
- Immutable by default (use replace() to create updated versions)
- Rich metadata support for extensibility
- Clear timestamps for audit trails
- UUID-based IDs for distributed systems
"""

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid


@dataclass(frozen=True)
class LeadRecord:
    """
    Canonical representation of a lead/contact in the AiCan system.

    A lead represents a potential customer who has expressed interest
    in AiCan products/services through any channel (email, web form,
    Gumroad, etc.).

    Examples:
        >>> lead = new_lead(
        ...     email="jane@example.com",
        ...     name="Jane Doe",
        ...     source="gumroad_sale",
        ...     tags=["paying_customer"]
        ... )
        >>> lead.email
        'jane@example.com'

        >>> # Update a lead (creates new instance)
        >>> updated = replace(lead, tags=lead.tags + ["vip"])
    """

    id: str
    email: str
    name: Optional[str] = None
    source: Optional[str] = None  # e.g., "email_inbound", "gumroad_sale", "website_form"
    tags: tuple = field(default_factory=tuple)  # Immutable list of tags
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self):
        """Validate email format."""
        if not self.email or "@" not in self.email:
            raise ValueError(f"Invalid email address: {self.email}")

        # Convert list to tuple for immutability
        if isinstance(self.tags, list):
            object.__setattr__(self, 'tags', tuple(self.tags))

    def with_tag(self, tag: str) -> "LeadRecord":
        """Create a new LeadRecord with an additional tag."""
        return replace(
            self,
            tags=self.tags + (tag,),
            updated_at=datetime.now(timezone.utc)
        )

    def with_metadata(self, **kwargs) -> "LeadRecord":
        """Create a new LeadRecord with updated metadata."""
        new_metadata = {**self.metadata, **kwargs}
        return replace(
            self,
            metadata=new_metadata,
            updated_at=datetime.now(timezone.utc)
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "email": self.email,
            "name": self.name,
            "source": self.source,
            "tags": list(self.tags),
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "LeadRecord":
        """Create LeadRecord from dictionary."""
        return cls(
            id=data["id"],
            email=data["email"],
            name=data.get("name"),
            source=data.get("source"),
            tags=tuple(data.get("tags", [])),
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
        )


@dataclass(frozen=True)
class OpportunityRecord:
    """
    Canonical representation of a sales opportunity in the AiCan system.

    An opportunity represents a potential or actual sale, tied to a lead.
    It tracks the sales pipeline stage, product, and estimated value.

    Stage values typically follow a progression like:
    - "new": Initial inquiry
    - "qualified": Validated fit
    - "proposal": Quote/proposal sent
    - "negotiation": In active discussion
    - "closed_won": Sale completed
    - "closed_lost": Opportunity lost

    Examples:
        >>> opp = new_opportunity(
        ...     lead_id="lead-123",
        ...     stage="qualified",
        ...     product_sku="aican-pro-monthly",
        ...     estimated_value_usd=49.99,
        ...     probability=0.7
        ... )
        >>> opp.stage
        'qualified'
    """

    id: str
    lead_id: str  # References LeadRecord.id
    stage: str  # Current pipeline stage
    product_sku: Optional[str] = None
    estimated_value_usd: Optional[float] = None
    actual_cost: Optional[float] = None  # Actual revenue received (for closed_won deals) - E1 metric tracking
    probability: Optional[float] = None  # 0.0–1.0 probability of closing
    notes: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    closed_at: Optional[datetime] = None

    def __post_init__(self):
        """Validate probability range."""
        if self.probability is not None:
            if not 0.0 <= self.probability <= 1.0:
                raise ValueError(f"Probability must be between 0 and 1: {self.probability}")

    def advance_stage(self, new_stage: str, notes: str = "") -> "OpportunityRecord":
        """Create a new OpportunityRecord with an advanced stage."""
        updated_notes = f"{self.notes}\n[{datetime.now(timezone.utc).isoformat()}] {notes}".strip()

        # Auto-set closed_at for closed stages
        closed_at = self.closed_at
        if new_stage.startswith("closed_") and not closed_at:
            closed_at = datetime.now(timezone.utc)

        return replace(
            self,
            stage=new_stage,
            notes=updated_notes,
            updated_at=datetime.now(timezone.utc),
            closed_at=closed_at
        )

    def with_metadata(self, **kwargs) -> "OpportunityRecord":
        """Create a new OpportunityRecord with updated metadata."""
        new_metadata = {**self.metadata, **kwargs}
        return replace(
            self,
            metadata=new_metadata,
            updated_at=datetime.now(timezone.utc)
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "lead_id": self.lead_id,
            "stage": self.stage,
            "product_sku": self.product_sku,
            "estimated_value_usd": self.estimated_value_usd,
            "actual_cost": self.actual_cost,
            "probability": self.probability,
            "notes": self.notes,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OpportunityRecord":
        """Create OpportunityRecord from dictionary."""
        return cls(
            id=data["id"],
            lead_id=data["lead_id"],
            stage=data["stage"],
            product_sku=data.get("product_sku"),
            estimated_value_usd=data.get("estimated_value_usd"),
            actual_cost=data.get("actual_cost"),
            probability=data.get("probability"),
            notes=data.get("notes", ""),
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            closed_at=datetime.fromisoformat(data["closed_at"]) if data.get("closed_at") else None,
        )


# Factory functions for convenience

def new_lead(
    email: str,
    name: Optional[str] = None,
    source: Optional[str] = None,
    tags: Optional[List[str]] = None,
    **metadata
) -> LeadRecord:
    """
    Factory helper to create a new lead with a UUID.

    Args:
        email: Lead's email address (required)
        name: Lead's full name
        source: How the lead was acquired (e.g., "gumroad_sale", "email_inbound")
        tags: List of tags for categorization
        **metadata: Additional metadata fields

    Returns:
        New LeadRecord instance

    Examples:
        >>> lead = new_lead("john@example.com", name="John Smith", source="website")
        >>> lead.id  # Auto-generated UUID
        'a1b2c3...'
    """
    return LeadRecord(
        id=str(uuid.uuid4()),
        email=email,
        name=name,
        source=source,
        tags=tuple(tags or []),
        metadata=metadata,
    )


def new_opportunity(
    lead_id: str,
    stage: str = "new",
    product_sku: Optional[str] = None,
    estimated_value_usd: Optional[float] = None,
    actual_cost: Optional[float] = None,
    probability: Optional[float] = None,
    **metadata
) -> OpportunityRecord:
    """
    Factory helper to create a new opportunity for a given lead.

    Args:
        lead_id: ID of the associated LeadRecord
        stage: Initial pipeline stage (default: "new")
        product_sku: Product identifier
        estimated_value_usd: Estimated deal value in USD
        actual_cost: Actual revenue received (for closed_won opportunities)
        probability: Close probability (0.0–1.0)
        **metadata: Additional metadata fields

    Returns:
        New OpportunityRecord instance

    Examples:
        >>> opp = new_opportunity(
        ...     lead_id="lead-123",
        ...     stage="qualified",
        ...     product_sku="aican-pro",
        ...     estimated_value_usd=49.99
        ... )
    """
    return OpportunityRecord(
        id=str(uuid.uuid4()),
        lead_id=lead_id,
        stage=stage,
        product_sku=product_sku,
        estimated_value_usd=estimated_value_usd,
        actual_cost=actual_cost,
        probability=probability,
        metadata=metadata,
    )
