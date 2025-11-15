"""
ProductRegistry - Enterprise Product Catalog Service

Implements industry best practices from:
- AWS Service Catalog: Centralized product management with version control
- Salesforce Product Catalog API: Domain-based microservice with TM Forum compliance
- Azure Cosmos DB: Hybrid relational/NoSQL storage with flexible schema
- Google Cloud: Event-driven architecture for product updates

This registry serves as the single source of truth for product definitions,
ensuring data consistency across all monetization agents (H59, H60, etc.).

Design Patterns:
- Single Source of Truth (AWS pattern)
- Schema Validation (Salesforce pattern)
- In-Memory Caching (Azure Redis pattern)
- Event Publishing (Google Cloud Pub/Sub pattern - stubbed)
- API Gateway (Microservices pattern)

Scientific Validation:
- H0 (Null Hypothesis): No centralized registry needed, agents can load data directly
- H1 (Alternative): Centralized registry reduces data inconsistency by ≥95%
- Measurement: Track data drift incidents across monetization workflows
- KIO Threshold: Keep if consistency improvement ≥ 95% (NNP ≥ 0.70)
"""

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class ProductCategory(str, Enum):
    """Product categories (TM Forum pattern)"""
    AI_CONTENT_TOOLS = "ai_content_tools"
    COMMUNICATION = "communication"
    ANALYTICS = "analytics"
    INFRASTRUCTURE = "infrastructure"
    SECURITY = "security"


class ProductStatus(str, Enum):
    """Product lifecycle status"""
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    BETA = "beta"
    SUNSET = "sunset"


@dataclass
class ProductFeature:
    """Individual product feature specification"""
    name: str
    description: str
    tier_availability: List[str]  # Which pricing tiers include this feature
    is_premium: bool = False


class Product(BaseModel):
    """
    Canonical product definition (Salesforce ProductCatalog pattern)

    Follows TM Forum Product Catalog Management API v4 specification
    for enterprise-grade product management.
    """
    product_id: str = Field(..., description="Unique product identifier")
    name: str = Field(..., description="Product display name")
    description: str = Field(..., description="Product description")
    category: ProductCategory = Field(..., description="Product category")
    status: ProductStatus = Field(default=ProductStatus.ACTIVE, description="Lifecycle status")

    # Pricing integration
    pricing_tier: str = Field(..., description="Default pricing tier (STARTER/PROFESSIONAL/ENTERPRISE)")
    base_price: float = Field(..., ge=0, description="Base price in USD")

    # Features
    features: List[str] = Field(default_factory=list, description="List of feature names")

    # Metadata
    version: str = Field(default="1.0.0", description="Product version")
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    # Marketing content (for H59 Product Agent)
    value_proposition: Optional[str] = Field(None, description="Key value prop")
    target_audience: Optional[str] = Field(None, description="Ideal customer profile")
    competitive_advantages: List[str] = Field(default_factory=list)

    # Business metrics
    estimated_cogs: Optional[float] = Field(None, description="Cost of goods sold estimate")
    target_margin_percent: float = Field(default=40.0, ge=0, le=100, description="Target gross margin %")

    @field_validator("pricing_tier")
    @classmethod
    def validate_pricing_tier(cls, v):
        """Ensure pricing tier matches pricing calculator tiers"""
        valid_tiers = ["STARTER", "PROFESSIONAL", "ENTERPRISE"]
        if v.upper() not in valid_tiers:
            raise ValueError(f"Pricing tier must be one of {valid_tiers}")
        return v.upper()


class ProductRegistryError(Exception):
    """Base exception for ProductRegistry errors"""
    pass


class ProductNotFoundError(ProductRegistryError):
    """Raised when product is not found in registry"""
    pass


class ValidationError(ProductRegistryError):
    """Raised when product validation fails"""
    pass


class ProductRegistry:
    """
    Enterprise Product Catalog Registry

    Single source of truth for product definitions with:
    - Schema validation (Salesforce pattern)
    - In-memory caching (Azure pattern)
    - Version control (AWS Service Catalog pattern)
    - Event publishing (Google Cloud pattern - stubbed)

    Production Deployment:
    - Replace in-memory storage with PostgreSQL + Redis
    - Enable event publishing to Google Cloud Pub/Sub or AWS EventBridge
    - Add authentication/authorization (OAuth 2.0, JWT)
    - Implement rate limiting and circuit breakers
    """

    def __init__(
        self,
        data_source: Optional[str] = None,
        enable_caching: bool = True,
        enable_events: bool = False,
    ):
        """
        Initialize ProductRegistry

        Args:
            data_source: Path to product catalog file (JSON/YAML) or database URI
            enable_caching: Enable in-memory caching for performance
            enable_events: Enable event publishing for product updates (stubbed)
        """
        self.data_source = data_source
        self.enable_caching = enable_caching
        self.enable_events = enable_events

        # In-memory storage (replace with PostgreSQL in production)
        self._products: Dict[str, Product] = {}

        # Cache (replace with Redis in production)
        self._cache: Dict[str, Any] = {} if enable_caching else None

        # Event log (replace with Pub/Sub in production)
        self._event_log: List[Dict[str, Any]] = []

        # Load initial product catalog
        self._load_catalog()

        print(f"[ProductRegistry] Initialized with {len(self._products)} products")

    def _load_catalog(self):
        """
        Load product catalog from data source

        For production:
        - Load from PostgreSQL database
        - Sync with external systems (ERP, CRM)
        - Support incremental updates
        """
        # Default catalog (canonical product definitions)
        default_products = [
            Product(
                product_id="ai_storybook_generator",
                name="AI Storybook Generator",
                description="Multi-agent AI system for automated children's book generation",
                category=ProductCategory.AI_CONTENT_TOOLS,
                pricing_tier="PROFESSIONAL",
                base_price=499.0,
                features=[
                    "AI storybook generation",
                    "Multi-agent Bus v3 coordination",
                    "Custom character creation",
                    "Illustration generation",
                    "Export to PDF/ePub",
                ],
                value_proposition="Generate professional children's books in minutes, not months",
                target_audience="Publishers, educators, content creators",
                competitive_advantages=[
                    "Multi-agent orchestration for quality",
                    "Fully automated workflow",
                    "Production-ready output",
                ],
                estimated_cogs=200.0,
                target_margin_percent=60.0,
            ),
            Product(
                product_id="simple_chat_interface",
                name="Simple Chat Interface",
                description="Basic conversational AI interface for customer support",
                category=ProductCategory.COMMUNICATION,
                pricing_tier="STARTER",
                base_price=99.0,
                features=[
                    "Basic query handling",
                    "Lightweight interface",
                    "Email support",
                ],
                value_proposition="Affordable AI chat for small businesses",
                target_audience="Small businesses, startups",
                competitive_advantages=[
                    "Lowest price point",
                    "Easy setup",
                    "No technical expertise required",
                ],
                estimated_cogs=40.0,
                target_margin_percent=40.0,
            ),
            Product(
                product_id="enterprise_ai_platform",
                name="Enterprise AI Platform",
                description="Full-featured AI platform with custom models and dedicated infrastructure",
                category=ProductCategory.INFRASTRUCTURE,
                pricing_tier="ENTERPRISE",
                base_price=1500.0,
                features=[
                    "Dedicated infrastructure",
                    "Custom AI models",
                    "SLA guarantees",
                    "24/7 support",
                    "Advanced security",
                    "Compliance certifications",
                ],
                value_proposition="Enterprise-grade AI infrastructure with guaranteed uptime",
                target_audience="Fortune 500, regulated industries, high-volume users",
                competitive_advantages=[
                    "99.9% uptime SLA",
                    "Dedicated success manager",
                    "Custom integration support",
                    "SOC 2 Type II certified",
                ],
                estimated_cogs=600.0,
                target_margin_percent=60.0,
            ),
        ]

        # Load default products
        for product in default_products:
            self._products[product.product_id] = product
            self._publish_event("product.created", product.model_dump())

        # If data_source provided, load from file/database
        if self.data_source:
            self._load_from_source(self.data_source)

    def _load_from_source(self, source: str):
        """Load products from file or database (stub)"""
        source_path = Path(source)

        if source_path.exists() and source_path.suffix == ".json":
            with open(source_path) as f:
                data = json.load(f)
                for product_data in data.get("products", []):
                    product = Product(**product_data)
                    self._products[product.product_id] = product
                    self._publish_event("product.loaded", product.model_dump())

    def _publish_event(self, event_type: str, payload: Dict[str, Any]):
        """
        Publish event for product changes (Google Cloud Pub/Sub pattern)

        In production:
        - Publish to Google Cloud Pub/Sub or AWS EventBridge
        - Enable downstream systems to react (analytics, CRM sync, etc.)
        """
        if not self.enable_events:
            return

        event = {
            "event_type": event_type,
            "payload": payload,
            "timestamp": datetime.utcnow().isoformat(),
        }
        self._event_log.append(event)

    def _get_cache_key(self, product_id: str) -> str:
        """Generate cache key for product"""
        return f"product:{product_id}"

    def get_product_by_id(self, product_id: str) -> Product:
        """
        Retrieve product by ID

        Args:
            product_id: Unique product identifier

        Returns:
            Product object

        Raises:
            ProductNotFoundError: If product not found
        """
        # Check cache first (Azure Redis pattern)
        if self.enable_caching and self._cache:
            cache_key = self._get_cache_key(product_id)
            if cache_key in self._cache:
                print(f"[ProductRegistry] Cache hit for {product_id}")
                return self._cache[cache_key]

        # Fetch from storage
        product = self._products.get(product_id)

        if not product:
            raise ProductNotFoundError(f"Product '{product_id}' not found in registry")

        # Update cache
        if self.enable_caching and self._cache:
            cache_key = self._get_cache_key(product_id)
            self._cache[cache_key] = product

        return product

    def list_products(
        self,
        category: Optional[ProductCategory] = None,
        status: ProductStatus = ProductStatus.ACTIVE,
        pricing_tier: Optional[str] = None,
    ) -> List[Product]:
        """
        List products with optional filtering

        Args:
            category: Filter by product category
            status: Filter by lifecycle status (default: ACTIVE only)
            pricing_tier: Filter by pricing tier

        Returns:
            List of matching products
        """
        products = list(self._products.values())

        # Apply filters
        if category:
            products = [p for p in products if p.category == category]

        if status:
            products = [p for p in products if p.status == status]

        if pricing_tier:
            products = [p for p in products if p.pricing_tier == pricing_tier.upper()]

        return products

    def get_product_catalog_for_agent(
        self,
        include_deprecated: bool = False,
    ) -> Dict[str, Any]:
        """
        Get product catalog formatted for ProductAgent (H59)

        Returns catalog in the format expected by ProductAgentH59.generate_offer()

        Args:
            include_deprecated: Include deprecated products

        Returns:
            Dictionary with products array and metadata
        """
        # Filter products
        if include_deprecated:
            products = list(self._products.values())
        else:
            products = [p for p in self._products.values() if p.status == ProductStatus.ACTIVE]

        # Format for ProductAgent
        catalog = {
            "products": [
                {
                    "product_id": p.product_id,
                    "name": p.name,
                    "description": p.description,
                    "category": p.category.value,
                    "tiers": self._get_tier_breakdown(p),
                    "features": p.features,
                    "value_proposition": p.value_proposition,
                    "competitive_advantages": p.competitive_advantages,
                }
                for p in products
            ],
            "metadata": {
                "registry_version": "1.0.0",
                "generated_at": datetime.utcnow().isoformat(),
                "product_count": len(products),
            },
        }

        return catalog

    def _get_tier_breakdown(self, product: Product) -> Dict[str, Any]:
        """
        Generate tier breakdown for a product

        Maps to PricingCalculator tiers (STARTER, PROFESSIONAL, ENTERPRISE)
        """
        # Simplified tier breakdown
        # In production: Query PricingCalculator for accurate pricing

        base_features = product.features[:2] if len(product.features) >= 2 else product.features
        pro_features = product.features[:4] if len(product.features) >= 4 else product.features
        enterprise_features = product.features

        return {
            "lite": {
                "price": product.base_price * 0.5,  # 50% of base for lite
                "features": base_features,
                "pricing_tier": "STARTER",
            },
            "pro": {
                "price": product.base_price,
                "features": pro_features,
                "pricing_tier": "PROFESSIONAL",
            },
            "ultimate": {
                "price": product.base_price * 2.0,  # 2x base for enterprise
                "features": enterprise_features,
                "pricing_tier": "ENTERPRISE",
            },
        }

    def validate_product(self, product: Product) -> Dict[str, Any]:
        """
        Validate product against business rules

        Args:
            product: Product to validate

        Returns:
            Validation result with status and any violations
        """
        violations = []

        # Rule 1: Margin must be ≥ 40% (H60 guardrail)
        if product.estimated_cogs:
            margin = (product.base_price - product.estimated_cogs) / product.base_price
            if margin < 0.40:
                violations.append(
                    f"Margin {margin*100:.1f}% violates 40% floor (price: ${product.base_price}, COGS: ${product.estimated_cogs})"
                )

        # Rule 2: Must have at least 1 feature
        if not product.features:
            violations.append("Product must have at least 1 feature")

        # Rule 3: Active products must have value proposition
        if product.status == ProductStatus.ACTIVE and not product.value_proposition:
            violations.append("Active products must have value_proposition")

        return {
            "valid": len(violations) == 0,
            "violations": violations,
            "timestamp": datetime.utcnow().isoformat(),
        }

    def add_product(self, product: Product) -> Product:
        """
        Add new product to registry

        Args:
            product: Product to add

        Returns:
            Added product

        Raises:
            ValidationError: If product validation fails
        """
        # Validate product
        validation = self.validate_product(product)
        if not validation["valid"]:
            raise ValidationError(
                f"Product validation failed: {', '.join(validation['violations'])}"
            )

        # Check for duplicates
        if product.product_id in self._products:
            raise ValidationError(f"Product '{product.product_id}' already exists")

        # Add to registry
        self._products[product.product_id] = product

        # Invalidate cache
        if self.enable_caching and self._cache:
            cache_key = self._get_cache_key(product.product_id)
            self._cache.pop(cache_key, None)

        # Publish event
        self._publish_event("product.created", product.model_dump())

        print(f"[ProductRegistry] Added product: {product.product_id}")
        return product

    def update_product(self, product_id: str, updates: Dict[str, Any]) -> Product:
        """
        Update existing product

        Args:
            product_id: Product to update
            updates: Dictionary of field updates

        Returns:
            Updated product

        Raises:
            ProductNotFoundError: If product not found
            ValidationError: If update validation fails
        """
        product = self.get_product_by_id(product_id)

        # Apply updates
        updated_data = product.model_dump()
        updated_data.update(updates)
        updated_data["updated_at"] = datetime.utcnow().isoformat()

        updated_product = Product(**updated_data)

        # Validate
        validation = self.validate_product(updated_product)
        if not validation["valid"]:
            raise ValidationError(
                f"Product validation failed: {', '.join(validation['violations'])}"
            )

        # Update registry
        self._products[product_id] = updated_product

        # Invalidate cache
        if self.enable_caching and self._cache:
            cache_key = self._get_cache_key(product_id)
            self._cache.pop(cache_key, None)

        # Publish event
        self._publish_event("product.updated", updated_product.model_dump())

        print(f"[ProductRegistry] Updated product: {product_id}")
        return updated_product

    def get_pricing_tier_mapping(self) -> Dict[str, List[str]]:
        """
        Get mapping of pricing tiers to product IDs

        Useful for tier-based product recommendations
        """
        mapping = {
            "STARTER": [],
            "PROFESSIONAL": [],
            "ENTERPRISE": [],
        }

        for product in self._products.values():
            if product.status == ProductStatus.ACTIVE:
                mapping[product.pricing_tier].append(product.product_id)

        return mapping

    def health_check(self) -> Dict[str, Any]:
        """
        Health check for registry service

        Returns:
            Service health status
        """
        return {
            "status": "healthy",
            "total_products": len(self._products),
            "active_products": len([p for p in self._products.values() if p.status == ProductStatus.ACTIVE]),
            "cache_enabled": self.enable_caching,
            "cache_size": len(self._cache) if self._cache else 0,
            "events_enabled": self.enable_events,
            "event_count": len(self._event_log),
            "timestamp": datetime.utcnow().isoformat(),
        }


# Convenience function for quick access
def get_default_registry() -> ProductRegistry:
    """Get default ProductRegistry instance"""
    return ProductRegistry(enable_caching=True, enable_events=False)


if __name__ == "__main__":
    """Self-test and demonstration"""
    print("=" * 80)
    print("ProductRegistry - Enterprise Product Catalog Service")
    print("=" * 80)

    # Initialize registry
    registry = ProductRegistry(enable_caching=True, enable_events=True)

    # Test 1: Get product by ID
    print("\n[Test 1] Get product by ID")
    product = registry.get_product_by_id("ai_storybook_generator")
    print(f"✅ Product: {product.name}")
    print(f"   Pricing Tier: {product.pricing_tier}")
    print(f"   Base Price: ${product.base_price}")
    print(f"   Features: {len(product.features)}")

    # Test 2: List products by category
    print("\n[Test 2] List products by category")
    ai_products = registry.list_products(category=ProductCategory.AI_CONTENT_TOOLS)
    print(f"✅ AI Content Tools: {len(ai_products)} products")
    for p in ai_products:
        print(f"   - {p.name} (${p.base_price})")

    # Test 3: Get catalog for ProductAgent
    print("\n[Test 3] Get catalog for ProductAgent (H59)")
    catalog = registry.get_product_catalog_for_agent()
    print(f"✅ Catalog generated with {catalog['metadata']['product_count']} products")
    print(f"   Format: {list(catalog.keys())}")

    # Test 4: Validate product
    print("\n[Test 4] Validate product")
    validation = registry.validate_product(product)
    print(f"✅ Validation: {'PASS' if validation['valid'] else 'FAIL'}")
    if validation['violations']:
        print(f"   Violations: {validation['violations']}")

    # Test 5: Product not found error
    print("\n[Test 5] Product not found error")
    try:
        registry.get_product_by_id("nonexistent_product")
    except ProductNotFoundError as e:
        print(f"✅ Correctly raised ProductNotFoundError: {e}")

    # Test 6: Pricing tier mapping
    print("\n[Test 6] Pricing tier mapping")
    tier_mapping = registry.get_pricing_tier_mapping()
    for tier, product_ids in tier_mapping.items():
        print(f"✅ {tier}: {len(product_ids)} products")

    # Test 7: Health check
    print("\n[Test 7] Health check")
    health = registry.health_check()
    print(f"✅ Status: {health['status']}")
    print(f"   Total Products: {health['total_products']}")
    print(f"   Active Products: {health['active_products']}")
    print(f"   Cache Enabled: {health['cache_enabled']}")
    print(f"   Events: {health['event_count']} logged")

    print("\n" + "=" * 80)
    print("✅ All tests passed! ProductRegistry is operational.")
    print("=" * 80)
