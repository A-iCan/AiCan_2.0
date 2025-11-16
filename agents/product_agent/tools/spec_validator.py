"""
SpecValidator Tool - Validates product specifications before content generation.

This tool serves as a guardrail to ensure only properly defined products
generate content, preventing low-quality outputs and maintaining brand integrity.
"""

class SpecValidator:
    def __init__(self):
        """Initialize the SpecValidator with validation rules."""
        self.required_fields = ['features', 'price']
        self.min_features = 1
        print("[SpecValidator] Initialized with validation rules.")

    def validate_spec(self, spec: dict) -> bool:
        """
        Validate a product specification against quality standards.

        Args:
            spec: Product specification dictionary to validate.

        Returns:
            True if specification meets all validation criteria, False otherwise.
        """
        print("[SpecValidator] Validating product specification...")

        # Check required fields exist
        for field in self.required_fields:
            if field not in spec:
                print(f"[SpecValidator] FAILED: Missing required field '{field}'")
                return False

        # Validate features
        features = spec.get('features', [])
        if not isinstance(features, list):
            print(f"[SpecValidator] FAILED: 'features' must be a list")
            return False

        if len(features) < self.min_features:
            print(f"[SpecValidator] FAILED: Must have at least {self.min_features} feature(s)")
            return False

        # Validate price
        price = spec.get('price')
        if not isinstance(price, (int, float)) or price < 0:
            print(f"[SpecValidator] FAILED: 'price' must be a non-negative number")
            return False

        print(f"[SpecValidator] PASSED: Specification valid ({len(features)} features, ${price})")
        return True

    def validate_batch(self, specs: dict) -> dict:
        """
        Validate multiple product specifications.

        Args:
            specs: Dictionary of product_id -> spec mappings.

        Returns:
            Dictionary with validation results for each product.
        """
        print(f"[SpecValidator] Validating {len(specs)} product specifications...")

        results = {}
        for product_id, spec in specs.items():
            results[product_id] = self.validate_spec(spec)

        passed = sum(1 for v in results.values() if v)
        total = len(results)
        print(f"[SpecValidator] Batch validation complete: {passed}/{total} passed")

        return results
