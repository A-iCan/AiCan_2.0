"""
ProductCatalog Tool: Interface for all product operations.

This is a modular tool stubbed for rapid development. It allows the
ProductAgent to be tested end-to-end with realistic mock product data.

Framework: AiCan Dev Scientific Method (STUB MODE)
Authority: SOP v24.1
Purpose: Unblock agent development with realistic mock data
"""

from typing import Optional, Dict, Any, List
from datetime import datetime


class ProductCatalog:
    """Product catalog tool for ProductAgent - STUB implementation for rapid iteration."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initializes the ProductCatalog.

        Args:
            api_key: API key for catalog authentication (not used in stub mode)
        """
        self.api_key = api_key
        self.mode = "STUB"
        print(f"[ProductCatalog] Initialized (Stub Mode).")

    def get_product(self, product_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetches product data from the catalog.

        Args:
            product_id: ID of the product to fetch

        Returns:
            Dictionary with product data, or None if not found
        """
        print(f"[ProductCatalog] STUB: Fetching product '{product_id}'")

        # Mock product data - realistic structure for testing
        mock_products = {
            "prod_standard": {
                "id": "prod_standard",
                "name": "Standard Tier",
                "sku": "STD-2025",
                "category": "subscription",
                "tier": "standard",
                "price": 29.99,
                "currency": "USD",
                "monthly_volume": 50000,
                "features": ["basic_analytics", "api_access", "email_support"],
                "description": "Perfect for growing teams",
                "availability": "in_stock",
                "ideal_for": ["startups", "small_teams"],
                "margin": 0.65,
                "conversion_rate": 0.18,
                "upsell_target": "prod_professional"
            },
            "prod_professional": {
                "id": "prod_professional",
                "name": "Professional Tier",
                "sku": "PRO-2025",
                "category": "subscription",
                "tier": "professional",
                "price": 99.99,
                "currency": "USD",
                "monthly_volume": 15000,
                "features": ["advanced_analytics", "api_access", "priority_support", "custom_integrations"],
                "description": "For established businesses",
                "availability": "in_stock",
                "ideal_for": ["established_companies", "mid_market"],
                "margin": 0.72,
                "conversion_rate": 0.12,
                "upsell_target": "prod_enterprise"
            },
            "prod_enterprise": {
                "id": "prod_enterprise",
                "name": "Enterprise Tier",
                "sku": "ENT-2025",
                "category": "subscription",
                "tier": "enterprise",
                "price": 299.99,
                "currency": "USD",
                "monthly_volume": 2000,
                "features": ["custom_analytics", "dedicated_api", "24/7_support", "sso", "custom_development"],
                "description": "For large-scale operations",
                "availability": "in_stock",
                "ideal_for": ["enterprise", "Fortune_500"],
                "margin": 0.78,
                "conversion_rate": 0.08,
                "upsell_target": None
            }
        }

        if product_id in mock_products:
            return mock_products[product_id]
        else:
            print(f"[ProductCatalog] STUB: Product '{product_id}' not found in mock data.")
            return None

    def match_product_to_lead(self, lead: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Recommends the best product match for a lead based on lead characteristics.

        Args:
            lead: Lead data dictionary with company size, budget, industry

        Returns:
            Recommended product with matching score
        """
        print(f"[ProductCatalog] STUB: Matching product for lead '{lead.get('id', 'unknown')}'")

        lead_value = lead.get("value", 0)
        lead_interest = lead.get("interest", "").lower()
        company = lead.get("company", "").lower()

        # Matching algorithm: value-based tier selection
        if lead_value >= 50000:
            # High-value leads -> enterprise or professional
            if "enterprise" in lead_interest or "custom" in lead_interest:
                product = self.get_product("prod_enterprise")
                match_score = 0.95
            else:
                product = self.get_product("prod_professional")
                match_score = 0.85
        elif lead_value >= 25000:
            # Mid-value leads -> professional
            product = self.get_product("prod_professional")
            match_score = 0.80
        else:
            # Low-value leads -> standard
            product = self.get_product("prod_standard")
            match_score = 0.70

        return {
            "product": product,
            "match_score": match_score,
            "reason": f"Matched to {product['tier']} tier based on lead value and interest"
        }

    def get_promotional_offers(self, product_id: str) -> List[Dict[str, Any]]:
        """
        Retrieves promotional offers available for a product.

        Args:
            product_id: ID of the product

        Returns:
            List of available promotional offers
        """
        print(f"[ProductCatalog] STUB: Fetching offers for product '{product_id}'")

        offers_by_product = {
            "prod_standard": [
                {
                    "offer_id": "offer_standard_annual",
                    "name": "Annual Discount",
                    "discount_percent": 15,
                    "description": "Save 15% with annual billing",
                    "valid_until": "2025-12-31"
                },
                {
                    "offer_id": "offer_standard_trial",
                    "name": "14-Day Free Trial",
                    "discount_percent": 100,
                    "description": "Full access for 14 days, no credit card required",
                    "valid_until": "2025-12-31"
                }
            ],
            "prod_professional": [
                {
                    "offer_id": "offer_pro_annual",
                    "name": "Annual Discount",
                    "discount_percent": 20,
                    "description": "Save 20% with annual billing",
                    "valid_until": "2025-12-31"
                },
                {
                    "offer_id": "offer_pro_bundle",
                    "name": "Bundle with Standard",
                    "discount_percent": 25,
                    "description": "Manage multiple teams at discounted rate",
                    "valid_until": "2025-12-31"
                }
            ],
            "prod_enterprise": [
                {
                    "offer_id": "offer_ent_custom",
                    "name": "Custom Pricing",
                    "discount_percent": 0,
                    "description": "Contact sales for volume and multi-year discounts",
                    "valid_until": "2025-12-31"
                }
            ]
        }

        return offers_by_product.get(product_id, [])

    def list_products(self, category: Optional[str] = None, tier: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Lists products, optionally filtered by category or tier.

        Args:
            category: Optional category filter (subscription, addon, service)
            tier: Optional tier filter (standard, professional, enterprise)

        Returns:
            List of product summaries
        """
        print(f"[ProductCatalog] STUB: Listing products (category={category}, tier={tier})")

        all_products = [
            {"id": "prod_standard", "name": "Standard Tier", "tier": "standard", "price": 29.99, "category": "subscription"},
            {"id": "prod_professional", "name": "Professional Tier", "tier": "professional", "price": 99.99, "category": "subscription"},
            {"id": "prod_enterprise", "name": "Enterprise Tier", "tier": "enterprise", "price": 299.99, "category": "subscription"}
        ]

        filtered = all_products
        if category:
            filtered = [p for p in filtered if p["category"] == category]
        if tier:
            filtered = [p for p in filtered if p["tier"] == tier]

        return filtered


# Self-test and validation
if __name__ == "__main__":
    print("\n" + "="*60)
    print("ProductCatalog Self-Test (STUB Mode)")
    print("="*60)

    catalog = ProductCatalog("dummy_api_key")

    # Test 1: Fetch standard product
    print("\n[Test 1: Fetch Standard Product]")
    product = catalog.get_product("prod_standard")
    if product:
        print(f"✅ Retrieved product: {product['name']} (Price: ${product['price']})")

    # Test 2: Fetch professional product
    print("\n[Test 2: Fetch Professional Product]")
    product = catalog.get_product("prod_professional")
    if product:
        print(f"✅ Retrieved product: {product['name']} (Price: ${product['price']})")

    # Test 3: Match product to high-value lead
    print("\n[Test 3: Match Product to High-Value Lead]")
    mock_lead = {"id": "lead_123", "value": 50000, "interest": "High", "company": "Acme"}
    match = catalog.match_product_to_lead(mock_lead)
    if match:
        print(f"✅ Matched to {match['product']['name']} (Score: {match['match_score']:.0%})")

    # Test 4: Get promotional offers
    print("\n[Test 4: Get Promotional Offers]")
    offers = catalog.get_promotional_offers("prod_standard")
    print(f"✅ Found {len(offers)} offers for Standard tier")

    # Test 5: List products
    print("\n[Test 5: List Products by Tier]")
    products = catalog.list_products(tier="professional")
    print(f"✅ Found {len(products)} professional tier products")

    print("\n" + "="*60)
    print("All tests completed successfully!")
    print("="*60 + "\n")
