#!/usr/bin/env python3
"""
Cost tracking and margin enforcement for AiCan.

Implements tracking of costs across evaluations, offer generation, and API calls.
Enforces non-negotiable 40% minimum margin floor on all pricing.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Any, Optional, List
from datetime import datetime


class CostCategory(Enum):
    """Categories of costs."""
    EVALUATION = "evaluation"
    OFFER_GENERATION = "offer_generation"
    API_CALL = "api_call"


@dataclass
class CostRecord:
    """Single cost record."""
    timestamp: datetime
    category: CostCategory
    amount: float
    correlation_id: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class CostTracker:
    """
    Tracks costs across evaluation, offer generation, and API calls.

    Non-negotiable margin floor: 40% gross margin on all pricing.
    """

    MINIMUM_MARGIN_PERCENT = 40.0

    # Base costs (in dollars)
    BASE_EVALUATION_COST = 150.0
    OFFER_GENERATION_COST = 50.0
    API_COST_PER_100_TOKENS = 0.01

    # Priority multipliers
    PRIORITY_MULTIPLIERS = {
        "low": 0.5,
        "medium": 1.0,
        "high": 1.5,
        "critical": 2.0,
    }

    def __init__(self):
        """Initialize tracker."""
        self.records: List[CostRecord] = []

    def track_evaluation(
        self,
        evaluation_name: str,
        priority: str,
        correlation_id: str
    ) -> Dict[str, Any]:
        """Track evaluation cost.

        Args:
            evaluation_name: Name of evaluation (e.g., "Dashboard")
            priority: Priority level (low, medium, high, critical)
            correlation_id: Correlation ID for tracking

        Returns:
            Dictionary with cost, total_to_date
        """
        multiplier = self.PRIORITY_MULTIPLIERS.get(priority, 1.0)
        cost = self.BASE_EVALUATION_COST * multiplier

        record = CostRecord(
            timestamp=datetime.utcnow(),
            category=CostCategory.EVALUATION,
            amount=cost,
            correlation_id=correlation_id,
            metadata={
                "evaluation_name": evaluation_name,
                "priority": priority,
            }
        )
        self.records.append(record)

        return {
            "cost": cost,
            "total_to_date": self.get_total_costs(),
        }

    def track_offer(
        self,
        offer_id: str,
        priority: str,
        price: float,
        correlation_id: str
    ) -> Dict[str, Any]:
        """Track offer generation cost and validate margin.

        Args:
            offer_id: Offer identifier
            priority: Priority level
            price: Proposed price
            correlation_id: Correlation ID

        Returns:
            Dictionary with status, cost, price, margin_percent, and optional shortfall
        """
        cost = self.OFFER_GENERATION_COST

        # Calculate margin
        if price <= 0:
            margin_percent = 0.0
        else:
            margin_percent = ((price - cost) / price) * 100

        # Check margin floor
        if margin_percent < self.MINIMUM_MARGIN_PERCENT:
            shortfall = (self.MINIMUM_MARGIN_PERCENT / 100) * price - (price - cost)

            return {
                "status": "margin_violation",
                "cost": cost,
                "price": price,
                "margin_percent": round(margin_percent, 1),
                "shortfall": round(shortfall, 2),
            }

        # Record the cost
        record = CostRecord(
            timestamp=datetime.utcnow(),
            category=CostCategory.OFFER_GENERATION,
            amount=cost,
            correlation_id=correlation_id,
            metadata={
                "offer_id": offer_id,
                "price": price,
                "margin_percent": margin_percent,
            }
        )
        self.records.append(record)

        return {
            "status": "ok",
            "cost": cost,
            "price": price,
            "margin_percent": round(margin_percent, 1),
        }

    def track_api_call(
        self,
        endpoint: str,
        tokens: int,
        correlation_id: str
    ) -> Dict[str, Any]:
        """Track API call cost.

        Args:
            endpoint: API endpoint called
            tokens: Number of tokens used
            correlation_id: Correlation ID

        Returns:
            Dictionary with cost, tokens, endpoint
        """
        # Cost = (tokens / 100) * 0.01
        cost = (tokens / 100) * self.API_COST_PER_100_TOKENS

        record = CostRecord(
            timestamp=datetime.utcnow(),
            category=CostCategory.API_CALL,
            amount=cost,
            correlation_id=correlation_id,
            metadata={
                "endpoint": endpoint,
                "tokens": tokens,
            }
        )
        self.records.append(record)

        return {
            "cost": round(cost, 4),
            "tokens": tokens,
            "endpoint": endpoint,
        }

    def validate_pricing(
        self,
        cost: float,
        price: float
    ) -> Dict[str, Any]:
        """Validate price meets margin floor.

        Args:
            cost: Cost basis
            price: Proposed price

        Returns:
            Dictionary with valid, margin_percent, meets_guardrail, and optional messages
        """
        # Validation: price must be positive
        if price <= 0:
            return {
                "valid": False,
                "margin_percent": 0.0,
                "meets_guardrail": False,
                "reason": "Price must be positive",
            }

        # Calculate margin
        margin_percent = ((price - cost) / price) * 100

        # Check floor
        meets_guardrail = margin_percent >= self.MINIMUM_MARGIN_PERCENT

        if not meets_guardrail:
            # Calculate minimum required price for 40% margin
            # margin = (price - cost) / price
            # 0.40 = (price - cost) / price
            # 0.40 * price = price - cost
            # cost = price - 0.40 * price = 0.60 * price
            # price = cost / 0.60
            minimum_required_price = cost / 0.6

            return {
                "valid": False,
                "margin_percent": round(margin_percent, 1),
                "meets_guardrail": False,
                "minimum_required_price": round(minimum_required_price, 2),
            }

        return {
            "valid": True,
            "margin_percent": round(margin_percent, 1),
            "meets_guardrail": True,
        }

    def get_total_costs(self) -> float:
        """Get total costs across all records.

        Returns:
            Total cost in dollars
        """
        return sum(record.amount for record in self.records)

    def get_cost_report(self) -> Dict[str, Any]:
        """Generate comprehensive cost report.

        Returns:
            Dictionary with totals and breakdown by category
        """
        by_category = {}

        for category in CostCategory:
            records = [r for r in self.records if r.category == category]
            by_category[category.value] = {
                "count": len(records),
                "total": round(sum(r.amount for r in records), 2),
            }

        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_costs": round(self.get_total_costs(), 2),
            "total_records": len(self.records),
            "by_category": by_category,
        }

    def get_margin_report(self) -> Dict[str, Any]:
        """Generate margin analysis report.

        Returns:
            Dictionary with margin statistics and compliance status
        """
        offer_records = [r for r in self.records if r.category == CostCategory.OFFER_GENERATION]

        if not offer_records:
            return {
                "total_offers": 0,
                "average_margin": 0.0,
                "min_margin": 0.0,
                "max_margin": 0.0,
                "margin_floor": self.MINIMUM_MARGIN_PERCENT,
                "compliance": "pass",
                "guardrail_violations": 0,
            }

        margins = [r.metadata.get("margin_percent", 0.0) for r in offer_records]
        violations = sum(1 for m in margins if m < self.MINIMUM_MARGIN_PERCENT)

        return {
            "total_offers": len(offer_records),
            "average_margin": round(sum(margins) / len(margins), 1),
            "min_margin": round(min(margins), 1),
            "max_margin": round(max(margins), 1),
            "margin_floor": self.MINIMUM_MARGIN_PERCENT,
            "compliance": "fail" if violations > 0 else "pass",
            "guardrail_violations": violations,
        }
