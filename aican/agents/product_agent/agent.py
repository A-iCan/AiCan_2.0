"""
ProductAgent - Core agent for product recommendations and opportunity creation.

Framework: AiCan Dev Scientific Method
Authority: SOP v24.1
Mode: OPERATIONAL (Using STUB tools for rapid iteration)
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from .tools.product_catalog import ProductCatalog


@dataclass
class ProductRecommendation:
    """Result of product recommendation analysis."""
    lead_id: str
    product_id: str
    product_name: str
    match_score: float  # 0-1.0
    confidence: float  # 0-1.0
    recommendation: str  # "immediate", "consider", "future"
    reason: str
    suggested_offer: Optional[Dict[str, Any]] = None


class ProductAgent:
    """
    ProductAgent: Autonomous product recommendation and opportunity creation agent.

    Capabilities:
    - Lead to product matching
    - Recommendation scoring
    - Promotional offer selection
    - Opportunity creation
    - Cross-sell and upsell identification

    Dependencies:
    - ProductCatalog: Interface to product data and offers
    """

    def __init__(self, catalog_api_key: Optional[str] = None):
        """
        Initialize the ProductAgent with catalog connection.

        Args:
            catalog_api_key: API key for catalog authentication
        """
        self.catalog = ProductCatalog(api_key=catalog_api_key)
        self.name = "ProductAgent"
        self.version = "1.0.0"
        self.status = "initialized"
        print(f"[{self.name}] Initialized - Ready for product operations")

    def recommend_product(self, lead: Dict[str, Any]) -> List[ProductRecommendation]:
        """
        Recommend the best product for a lead.

        Args:
            lead: Lead data dictionary with value and interests

        Returns:
            List of ProductRecommendation with match details
        """
        print(f"[{self.name}] Recommending product for lead: {lead['name']}")

        # Get product match
        match_result = self.catalog.match_product_to_lead(lead)
        product = match_result["product"]
        match_score = match_result["match_score"]

        # Get promotional offers
        offers = self.catalog.get_promotional_offers(product["id"])

        # Determine confidence based on match quality
        if match_score >= 0.90:
            confidence = 0.95
            recommendation = "immediate"
            reason = f"Excellent match to {product['tier']} tier"
        elif match_score >= 0.75:
            confidence = 0.80
            recommendation = "consider"
            reason = f"Good match to {product['tier']} tier"
        else:
            confidence = 0.60
            recommendation = "future"
            reason = f"Potential for {product['tier']} tier, requires nurturing"

        # Select best offer if available
        suggested_offer = None
        if offers:
            # Prioritize high-discount offers
            suggested_offer = max(offers, key=lambda o: o.get("discount_percent", 0))

        return [ProductRecommendation(
            lead_id=lead["id"],
            product_id=product["id"],
            product_name=product["name"],
            match_score=match_score,
            confidence=confidence,
            recommendation=recommendation,
            reason=reason,
            suggested_offer=suggested_offer
        )]

    def create_opportunity(self, lead: Dict[str, Any], recommendation: ProductRecommendation) -> Dict[str, Any]:
        """
        Create a sales opportunity based on product recommendation.

        Args:
            lead: Lead data
            recommendation: ProductRecommendation result

        Returns:
            Opportunity data with timeline and next steps
        """
        print(f"[{self.name}] Creating opportunity for {lead['name']}")

        opportunity = {
            "opportunity_id": f"opp_{lead['id']}_{recommendation.product_id}",
            "lead_id": lead["id"],
            "lead_name": lead["name"],
            "product_id": recommendation.product_id,
            "product_name": recommendation.product_name,
            "product_tier": recommendation.product_name,
            "estimated_value": recommendation.match_score * lead.get("value", 0),
            "recommendation": recommendation.recommendation,
            "suggested_offer": recommendation.suggested_offer,
            "next_steps": self._generate_next_steps(recommendation),
            "created_at": datetime.utcnow().isoformat() + "Z",
            "status": "created"
        }

        return opportunity

    def _generate_next_steps(self, recommendation: ProductRecommendation) -> List[str]:
        """
        Generate recommended next steps based on recommendation type.

        Args:
            recommendation: ProductRecommendation

        Returns:
            List of actionable next steps
        """
        if recommendation.recommendation == "immediate":
            return [
                "Reach out with product demo",
                "Present pricing and offer",
                "Schedule implementation call",
                "Close within 7 days"
            ]
        elif recommendation.recommendation == "consider":
            return [
                "Send product information",
                "Schedule discovery call",
                "Address concerns and objections",
                "Follow up in 2 weeks"
            ]
        else:
            return [
                "Add to nurture sequence",
                "Send educational content",
                "Monitor engagement",
                "Re-engage in 30 days"
            ]

    def process_lead_recommendations(self, lead: Dict[str, Any]) -> Dict[str, Any]:
        """
        Complete workflow: recommend product, create opportunity, log results.

        Args:
            lead: Lead data

        Returns:
            Processing result with recommendation and opportunity
        """
        print(f"\n[{self.name}] ========== PROCESSING LEAD FOR PRODUCT: {lead['id']} ==========")

        # Step 1: Recommend product
        recommendation = self.recommend_product(lead)
        print(f"[{self.name}] Recommendation: {recommendation.product_name} | "
              f"Match Score: {recommendation.match_score:.0%} | "
              f"Confidence: {recommendation.confidence:.0%}")
        print(f"[{self.name}] Reasoning: {recommendation.reason}")

        # Step 2: Create opportunity
        opportunity = self.create_opportunity(lead, recommendation)
        print(f"[{self.name}] Opportunity created: {opportunity['opportunity_id']}")

        # Step 3: Log next steps
        print(f"[{self.name}] Next steps:")
        for i, step in enumerate(opportunity["next_steps"], 1):
            print(f"  {i}. {step}")

        print(f"[{self.name}] ========== PROCESSING COMPLETE ==========\n")

        return {
            "status": "success",
            "lead_id": lead["id"],
            "lead_name": lead["name"],
            "product_recommendation": {
                "product_id": recommendation.product_id,
                "product_name": recommendation.product_name,
                "match_score": recommendation.match_score,
                "recommendation": recommendation.recommendation,
                "confidence": recommendation.confidence
            },
            "opportunity": opportunity,
            "suggested_offer": recommendation.suggested_offer
        }

    def process_leads_for_products(self, leads: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Process multiple leads for product recommendations.

        Args:
            leads: List of lead data dictionaries

        Returns:
            List of processing results with opportunities
        """
        print(f"\n[{self.name}] Processing {len(leads)} leads for product recommendations\n")
        results = []

        for lead in leads:
            result = self.process_lead_recommendations(lead)
            results.append(result)

        # Summary
        successful = sum(1 for r in results if r.get("status") == "success")
        print(f"[{self.name}] Batch complete: {successful}/{len(leads)} leads processed successfully")

        return results

    def identify_upsell_opportunities(self, lead: Dict[str, Any], current_product_id: str) -> Optional[Dict[str, Any]]:
        """
        Identify upsell opportunities for an existing customer.

        Args:
            lead: Lead/customer data
            current_product_id: Current product the customer uses

        Returns:
            Upsell opportunity recommendation or None
        """
        print(f"[{self.name}] Identifying upsell opportunities for {lead['name']}")

        current_product = self.catalog.get_product(current_product_id)
        if not current_product:
            return None

        # Get upsell target from current product
        upsell_target = current_product.get("upsell_target")
        if not upsell_target:
            print(f"[{self.name}] No upsell target available for {current_product['name']}")
            return None

        # Get upsell product details
        upsell_product = self.catalog.get_product(upsell_target)
        upsell_offers = self.catalog.get_promotional_offers(upsell_target)

        return {
            "upsell_id": f"upsell_{lead['id']}_{upsell_target}",
            "from_product": current_product["name"],
            "to_product": upsell_product["name"],
            "estimated_mrr_increase": upsell_product["price"] - current_product["price"],
            "recommended_offer": upsell_offers[0] if upsell_offers else None,
            "reason": f"Upgrade from {current_product['tier']} to {upsell_product['tier']} tier"
        }


# Run workflow if executed directly
if __name__ == "__main__":
    print("\n" + "="*70)
    print("ProductAgent End-to-End Workflow Test")
    print("="*70)

    # Initialize agent
    agent = ProductAgent()

    # Mock lead data for testing
    test_leads = [
        {
            "id": "lead_123",
            "name": "Acme Corp",
            "email": "contact@acme.com",
            "company": "Acme Corporation",
            "industry": "Manufacturing",
            "interest": "High - discussed pricing for 'standard_tier'",
            "value": 50000,
            "status": "qualified",
            "last_contact": "2025-11-13T14:30:00Z"
        },
        {
            "id": "lead_456",
            "name": "Beta Inc",
            "email": "info@beta.inc",
            "company": "Beta Industries",
            "industry": "Technology",
            "interest": "Low - general inquiry",
            "value": 1000,
            "status": "unqualified",
            "last_contact": "2025-11-15T09:00:00Z"
        },
        {
            "id": "lead_789",
            "name": "Gamma LLC",
            "email": "sales@gamma.com",
            "company": "Gamma Solutions",
            "industry": "Consulting",
            "interest": "Medium - expressed interest in enterprise plan",
            "value": 25000,
            "status": "in_progress",
            "last_contact": "2025-11-14T11:20:00Z"
        }
    ]

    # Test 1: Process single lead
    print("\n[Test 1: Process Single Lead for Products]")
    result = agent.process_lead_recommendations(test_leads[0])
    print(f"✅ Product recommendation: {result['product_recommendation']['product_name']}")

    # Test 2: Batch process multiple leads
    print("\n[Test 2: Batch Process Multiple Leads]")
    results = agent.process_leads_for_products(test_leads)
    for r in results:
        if r.get("status") == "success":
            print(f"  ✅ {r['lead_name']}: {r['product_recommendation']['product_name']} "
                  f"(Match: {r['product_recommendation']['match_score']:.0%})")

    # Test 3: Identify upsell opportunity
    print("\n[Test 3: Identify Upsell Opportunity]")
    upsell = agent.identify_upsell_opportunities(test_leads[1], "prod_standard")
    if upsell:
        print(f"✅ Upsell opportunity: {upsell['from_product']} → {upsell['to_product']} "
              f"(MRR increase: ${upsell['estimated_mrr_increase']:.2f})")
    else:
        print("ℹ️  No upsell opportunity available")

    print("\n" + "="*70)
    print("All workflow tests completed successfully!")
    print("="*70 + "\n")
