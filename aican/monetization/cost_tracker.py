#!/usr/bin/env python3
"""
Real cost tracking - integrates with evaluator and offer bridge.
Tracks all costs, margins, and enforces financial guardrails.
"""

import json
from typing import Dict, Optional, List
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class CostCategory(Enum):
    """Cost categorization."""
    EVALUATION = "evaluation"
    OFFER_GENERATION = "offer_generation"
    API_CALL = "api_call"
    LABOR = "labor"
    INFRASTRUCTURE = "infrastructure"
    MISC = "misc"


@dataclass
class CostRecord:
    """Single cost entry."""
    timestamp: str
    category: CostCategory
    amount: float
    description: str
    correlation_id: str
    metadata: Dict


class CostTracker:
    """Real cost tracking with margin enforcement."""

    MINIMUM_MARGIN_PERCENT = 40.0  # Non-negotiable

    def __init__(self):
        self.records: List[CostRecord] = []
        self.evaluation_cost = 150.0  # $1.50 per evaluation
        self.offer_generation_cost = 50.0  # $0.50 per offer
        self.api_call_cost = 0.01  # $0.01 per API call

    def track_evaluation(
        self,
        page_title: str,
        priority_level: str,
        correlation_id: str
    ) -> Dict:
        """Track cost of Lighthouse evaluation."""
        cost = self.evaluation_cost

        # Price adjustments by priority
        priority_multiplier = {
            "critical": 2.0,
            "high": 1.5,
            "medium": 1.0,
            "low": 0.5
        }

        adjusted_cost = cost * priority_multiplier.get(priority_level, 1.0)

        record = CostRecord(
            timestamp=datetime.now().isoformat(),
            category=CostCategory.EVALUATION,
            amount=adjusted_cost,
            description=f"Evaluation: {page_title} ({priority_level})",
            correlation_id=correlation_id,
            metadata={"priority": priority_level}
        )

        self.records.append(record)

        return {
            "cost": adjusted_cost,
            "cost_key": "evaluation",
            "total_to_date": self.get_total_costs()
        }

    def track_offer(
        self,
        offer_id: str,
        priority_level: str,
        price: float,
        correlation_id: str
    ) -> Dict:
        """Track cost of offer generation + check margin."""
        generation_cost = self.offer_generation_cost

        record = CostRecord(
            timestamp=datetime.now().isoformat(),
            category=CostCategory.OFFER_GENERATION,
            amount=generation_cost,
            description=f"Offer generation: {offer_id}",
            correlation_id=correlation_id,
            metadata={"offer_id": offer_id, "offer_price": price}
        )

        self.records.append(record)

        # Calculate margin
        margin_percent = ((price - generation_cost) / price) * 100

        # Check guardrail
        if margin_percent < self.MINIMUM_MARGIN_PERCENT:
            return {
                "status": "margin_violation",
                "cost": generation_cost,
                "price": price,
                "margin_percent": margin_percent,
                "minimum_required": self.MINIMUM_MARGIN_PERCENT,
                "shortfall": self.MINIMUM_MARGIN_PERCENT - margin_percent,
                "action": "ESCALATE - Price too low for margin floor"
            }

        return {
            "status": "ok",
            "cost": generation_cost,
            "price": price,
            "margin_percent": round(margin_percent, 1),
            "meets_guardrail": True
        }

    def track_api_call(
        self,
        endpoint: str,
        tokens_used: int,
        correlation_id: str
    ) -> Dict:
        """Track API call cost."""
        # Estimate: ~100 tokens per $0.01
        cost = (tokens_used / 100) * self.api_call_cost

        record = CostRecord(
            timestamp=datetime.now().isoformat(),
            category=CostCategory.API_CALL,
            amount=cost,
            description=f"API call: {endpoint}",
            correlation_id=correlation_id,
            metadata={"endpoint": endpoint, "tokens": tokens_used}
        )

        self.records.append(record)

        return {
            "cost": round(cost, 4),
            "tokens": tokens_used,
            "endpoint": endpoint
        }

    def get_total_costs(self) -> float:
        """Get total costs to date."""
        return sum(r.amount for r in self.records)

    def get_cost_report(self) -> Dict:
        """Get comprehensive cost report."""
        total = self.get_total_costs()

        # Group by category
        by_category = {}
        for record in self.records:
            cat = record.category.value
            if cat not in by_category:
                by_category[cat] = {"count": 0, "total": 0.0}
            by_category[cat]["count"] += 1
            by_category[cat]["total"] += record.amount

        return {
            "timestamp": datetime.now().isoformat(),
            "total_costs": round(total, 2),
            "total_records": len(self.records),
            "by_category": by_category,
            "records_sample": [
                {
                    "timestamp": r.timestamp,
                    "category": r.category.value,
                    "amount": r.amount,
                    "description": r.description
                }
                for r in self.records[-5:]  # Last 5 records
            ]
        }

    def validate_pricing(
        self,
        cost: float,
        proposed_price: float
    ) -> Dict:
        """Validate that proposed price meets margin floor."""

        if proposed_price <= 0:
            return {
                "valid": False,
                "reason": "Price must be positive",
                "cost": cost,
                "price": proposed_price
            }

        margin_percent = ((proposed_price - cost) / proposed_price) * 100

        if margin_percent < self.MINIMUM_MARGIN_PERCENT:
            return {
                "valid": False,
                "reason": f"Margin {margin_percent:.1f}% below {self.MINIMUM_MARGIN_PERCENT}% floor",
                "cost": cost,
                "price": proposed_price,
                "margin_percent": round(margin_percent, 1),
                "minimum_required_price": round(cost / (1 - self.MINIMUM_MARGIN_PERCENT/100), 2),
                "action": "REJECT - Increase price or reduce cost"
            }

        return {
            "valid": True,
            "cost": cost,
            "price": proposed_price,
            "margin_percent": round(margin_percent, 1),
            "meets_guardrail": True
        }

    def get_margin_report(self) -> Dict:
        """Get margin analysis across all transactions."""

        margins = []

        for record in self.records:
            if record.category == CostCategory.OFFER_GENERATION:
                offer_price = record.metadata.get("offer_price")
                if offer_price:
                    margin = ((offer_price - record.amount) / offer_price) * 100
                    margins.append({
                        "timestamp": record.timestamp,
                        "offer_id": record.metadata.get("offer_id"),
                        "cost": record.amount,
                        "price": offer_price,
                        "margin_percent": round(margin, 1)
                    })

        if not margins:
            return {
                "total_offers": 0,
                "average_margin": 0,
                "min_margin": 0,
                "max_margin": 0,
                "below_floor": 0
            }

        margin_values = [m["margin_percent"] for m in margins]
        below_floor = sum(1 for m in margin_values if m < self.MINIMUM_MARGIN_PERCENT)

        return {
            "total_offers": len(margins),
            "average_margin": round(sum(margin_values) / len(margin_values), 1),
            "min_margin": round(min(margin_values), 1),
            "max_margin": round(max(margin_values), 1),
            "below_floor": below_floor,
            "guardrail_violations": below_floor,
            "compliance": "pass" if below_floor == 0 else "fail",
            "margin_floor": self.MINIMUM_MARGIN_PERCENT,
            "sample_margins": margins[-5:]  # Last 5
        }


if __name__ == "__main__":
    tracker = CostTracker()

    # Test 1: Track evaluation
    print("TEST 1: Track evaluation")
    eval_cost = tracker.track_evaluation("Dashboard", "medium", "test-1")
    print(f"Evaluation cost: ${eval_cost['cost']}")
    print()

    # Test 2: Track offer + validate margin
    print("TEST 2: Track offer with margin validation")
    offer_result = tracker.track_offer("OFFER-123", "medium", 1500, "test-2")
    print(f"Offer status: {offer_result['status']}")
    print(f"Margin: {offer_result.get('margin_percent', 'N/A')}%")
    print()

    # Test 3: Price validation
    print("TEST 3: Price validation")
    validation = tracker.validate_pricing(150, 1500)
    print(f"Valid: {validation['valid']}")
    print(f"Margin: {validation['margin_percent']}%")
    print()

    # Test 4: Cost report
    print("TEST 4: Cost report")
    report = tracker.get_cost_report()
    print(json.dumps(report, indent=2))
    print()

    # Test 5: Margin report
    print("TEST 5: Margin report")
    margin_report = tracker.get_margin_report()
    print(json.dumps(margin_report, indent=2))
