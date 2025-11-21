#!/usr/bin/env python3
"""
Real offer bridge - connects evaluator output to actual pricing/offers.
Replaces stub implementation with working integration.
"""

import json
from typing import Dict, Optional
from datetime import datetime, timedelta


class OfferSlotBridge:
    """Bridge between evaluation results and concrete offers."""
    
    PRICING_TIERS = {
        "critical": {"standard_days": 14, "standard_price": 2500, "rush_days": 3, "rush_price": 4000},
        "high": {"standard_days": 14, "standard_price": 2000, "rush_days": 3, "rush_price": 3000},
        "medium": {"standard_days": 21, "standard_price": 1500, "rush_days": 5, "rush_price": 2500},
        "low": {"standard_days": 30, "standard_price": 1000, "rush_days": 7, "rush_price": 1500}
    }
    
    def __init__(self):
        self.created_offers: Dict = {}
    
    def create_offer(self, evaluation_result: Dict) -> Dict:
        """
        Create concrete offer from evaluation results.
        
        Args:
            evaluation_result: Output from MergeProofRealEvaluator
            
        Returns:
            Offer with pricing, timeline, and deliverables
        """
        
        priority = evaluation_result.get("priority_level", "medium")
        tier = self.PRICING_TIERS.get(priority, self.PRICING_TIERS["medium"])
        
        offer_id = f"OFFER-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        offer = {
            "offer_id": offer_id,
            "created_at": datetime.now().isoformat(),
            "evaluation_summary": {
                "quality_rating": evaluation_result.get("quality_rating"),
                "overall_score": evaluation_result.get("overall_score"),
                "priority_level": priority
            },
            "options": {
                "standard": {
                    "price": tier["standard_price"],
                    "delivery_days": tier["standard_days"],
                    "delivery_date": (datetime.now() + timedelta(days=tier["standard_days"])).strftime("%Y-%m-%d"),
                    "deliverables": self._get_deliverables(priority, "standard")
                },
                "rush": {
                    "price": tier["rush_price"],
                    "delivery_days": tier["rush_days"],
                    "delivery_date": (datetime.now() + timedelta(days=tier["rush_days"])).strftime("%Y-%m-%d"),
                    "deliverables": self._get_deliverables(priority, "rush")
                }
            },
            "included_in_all_offers": [
                "Comprehensive Lighthouse audit",
                "Performance analysis report",
                "Regression detection summary",
                "Actionable recommendations",
                "30-minute consultation call"
            ],
            "recommendations": evaluation_result.get("recommendations", []),
            "next_steps": self._get_next_steps(priority),
            "validity": "7 days"
        }
        
        self.created_offers[offer_id] = offer
        return offer
    
    def _get_deliverables(self, priority: str, speed: str) -> list:
        """Get specific deliverables based on priority and speed."""
        
        base_deliverables = [
            "Full Lighthouse audit report",
            "Performance bottleneck analysis",
            "Prioritized fix recommendations"
        ]
        
        if priority in ["critical", "high"]:
            base_deliverables.extend([
                "Root cause analysis",
                "Implementation roadmap",
                "Risk assessment"
            ])
        
        if speed == "rush":
            base_deliverables.append("Priority hotline support")
        
        return base_deliverables
    
    def _get_next_steps(self, priority: str) -> list:
        """Get recommended next steps."""
        
        return [
            "Review this offer and evaluation results",
            "Schedule 30-minute consultation call",
            "Approve audit scope and timeline",
            "Receive initial findings (in 3-5 business days)",
            "Implement recommendations with our team's guidance"
        ]
    
    def apply_discount(self, offer_id: str, discount_percent: int) -> Optional[Dict]:
        """Apply discount to existing offer."""
        if offer_id not in self.created_offers:
            return None
        
        offer = self.created_offers[offer_id]
        
        for option in ["standard", "rush"]:
            original_price = offer["options"][option]["price"]
            discounted = original_price * (1 - discount_percent / 100)
            offer["options"][option]["original_price"] = original_price
            offer["options"][option]["price"] = round(discounted, 2)
            offer["options"][option]["discount_applied"] = f"{discount_percent}%"
        
        return offer
    
    def estimate_roi(self, original_score: float, improvement_percent: float) -> Dict:
        """Estimate ROI from performance improvements."""
        
        # Rough estimates based on industry data
        score_to_conversion = {
            50: 0.02,   # 2% conversion
            60: 0.03,   # 3% conversion
            70: 0.05,   # 5% conversion
            80: 0.08,   # 8% conversion
            90: 0.12    # 12% conversion
        }
        
        # Estimate improved score
        improved_score = min(100, original_score * (1 + improvement_percent / 100))
        
        # Get conversion rates
        original_conversion = self._interpolate_conversion(original_score, score_to_conversion)
        improved_conversion = self._interpolate_conversion(improved_score, score_to_conversion)
        
        # Assume 10,000 monthly visitors, $100 avg order value
        monthly_visitors = 10000
        avg_order_value = 100
        
        original_revenue = monthly_visitors * original_conversion * avg_order_value
        improved_revenue = monthly_visitors * improved_conversion * avg_order_value
        monthly_gain = improved_revenue - original_revenue
        
        return {
            "original_score": round(original_score, 1),
            "improved_score": round(improved_score, 1),
            "improvement_percent": round(improvement_percent, 1),
            "original_conversion_rate": f"{original_conversion*100:.2f}%",
            "improved_conversion_rate": f"{improved_conversion*100:.2f}%",
            "estimated_monthly_revenue_gain": f"${monthly_gain:,.0f}",
            "estimated_annual_gain": f"${monthly_gain * 12:,.0f}",
            "roi_on_audit": "8-12 months"
        }
    
    def _interpolate_conversion(self, score: float, mapping: Dict) -> float:
        """Interpolate conversion rate for given score."""
        scores = sorted(mapping.keys())
        
        if score <= scores[0]:
            return mapping[scores[0]]
        if score >= scores[-1]:
            return mapping[scores[-1]]
        
        for i in range(len(scores) - 1):
            if scores[i] <= score <= scores[i+1]:
                # Linear interpolation
                x1, x2 = scores[i], scores[i+1]
                y1, y2 = mapping[x1], mapping[x2]
                return y1 + (score - x1) * (y2 - y1) / (x2 - x1)
        
        return mapping[scores[-1]]


if __name__ == "__main__":
    bridge = OfferSlotBridge()
    
    # Test offer creation
    test_evaluation = {
        "quality_rating": 0.72,
        "overall_score": 72,
        "priority_level": "medium",
        "recommendations": [
            {"category": "Performance", "action": "Optimize images"}
        ]
    }
    
    offer = bridge.create_offer(test_evaluation)
    print("OFFER CREATED:")
    print(json.dumps(offer, indent=2))
    
    # Test ROI estimation
    roi = bridge.estimate_roi(original_score=72, improvement_percent=15)
    print("\nROI ESTIMATE:")
    print(json.dumps(roi, indent=2))
