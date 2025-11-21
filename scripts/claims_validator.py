#!/usr/bin/env python3
"""
Claims Validator: Phase 1 MVP Guard System
Purpose: Prevent false product claims before merging PRs
Authority: SOP v25.2 § 0.9 IFF Protocol + Anti-Hallucination
"""

import sys
import re
import yaml
from pathlib import Path
from typing import Dict, List, Tuple, Optional


class ClaimsValidator:
    """Validates product claims against PRODUCT_CLASSIFICATIONS.yaml."""

    PRODUCT_CLASSIFICATIONS_PATH = ".claude/PRODUCT_CLASSIFICATIONS.yaml"

    # Patterns that indicate product status claims (not just features)
    CLAIM_PATTERNS = [
        r'production.{0,20}ready',
        r'ready.{0,20}merge',
        r'autonomous.{0,20}agent',
        r'fully.{0,20}automated',
        r'enterprise.{0,20}grade',
        r'guarantees?.{0,20}result',
        r'ai.{0,20}driven',
        r'self.{0,20}serv',
    ]

    def __init__(self):
        self.classifications = self._load_classifications()
        self.errors = []
        self.valid_claims = []

    def _load_classifications(self) -> Dict:
        """Load product classifications from YAML."""
        config_path = Path(self.PRODUCT_CLASSIFICATIONS_PATH)
        if not config_path.exists():
            raise FileNotFoundError(
                f"Product classifications not found at {self.PRODUCT_CLASSIFICATIONS_PATH}"
            )

        with open(config_path) as f:
            data = yaml.safe_load(f)
        return data.get("products", {})

    def validate_claim(self, product: str, claim: str) -> Tuple[bool, str]:
        """
        Validate a single claim against allowed/forbidden lists.

        Args:
            product: Product name (e.g., 'mergeproof')
            claim: Claim text to validate

        Returns:
            (is_valid, reason)
        """
        if product not in self.classifications:
            return False, f"Product '{product}' not found in classifications"

        product_config = self.classifications[product]

        # Check forbidden claims (hardblock)
        forbidden = product_config.get("forbidden_claims", [])
        for forbidden_claim in forbidden:
            if self._claim_matches(claim, forbidden_claim):
                return False, f"FORBIDDEN: Claim '{forbidden_claim}' not allowed"

        # Check if product is approved for sale
        # If not approved, be very strict
        approved_for_sale = product_config.get("approved_for_sale", False)
        if not approved_for_sale:
            # Only allow listed claims
            allowed = product_config.get("allowed_claims", [])
            match_found = False
            for allowed_claim in allowed:
                if self._claim_matches(claim, allowed_claim):
                    match_found = True
                    break

            if not match_found and any(
                kw in claim.lower() for kw in 
                ["production", "ready", "autonomous", "automated", "enterprise"]
            ):
                return False, f"Unapproved product cannot make claim: '{claim}'"

        return True, "VALID"

    def _claim_matches(self, claim: str, pattern: str) -> bool:
        """Check if claim matches pattern (case-insensitive substring)."""
        return pattern.lower() in claim.lower()

    def validate_file_content(self, file_path: str, content: str) -> bool:
        """
        Validate product status claims in a file.

        Returns True if all claims valid, False if any invalid.
        """
        product = self._detect_product(file_path)
        if not product:
            return True

        # Extract only status claims, not feature descriptions
        claims = self._extract_status_claims(content)

        if not claims:
            return True

        all_valid = True
        for claim in claims:
            is_valid, reason = self.validate_claim(product, claim)
            if not is_valid:
                self.errors.append(f"[{file_path}] {reason}")
                all_valid = False
            else:
                self.valid_claims.append(f"[{file_path}] ✅ Valid claim")

        return all_valid

    def _detect_product(self, file_path: str) -> Optional[str]:
        """Detect product from file path."""
        lower_path = file_path.lower()

        if "mergeproof" in lower_path:
            return "mergeproof"
        if "aican" in lower_path and "orchestrat" in lower_path:
            return "aican_orchestration"

        return None

    def _extract_status_claims(self, content: str) -> List[str]:
        """Extract product status claims (not feature descriptions)."""
        claims = []

        # Use regex patterns to find status claims
        for pattern in self.CLAIM_PATTERNS:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                # Get surrounding context (50 chars)
                start = max(0, match.start() - 50)
                end = min(len(content), match.end() + 50)
                context = content[start:end].strip()
                claims.append(context)

        return list(set(claims))  # Remove duplicates

    def run_validation(self, files: List[str]) -> int:
        """
        Run validation on list of files.

        Returns:
            Exit code (0 = success, 1 = failures found)
        """
        print("=" * 80)
        print("CLAIMS VALIDATOR - Phase 1 MVP")
        print("=" * 80)
        print()

        total_checked = 0
        for file_path in files:
            if not self._should_validate_file(file_path):
                continue

            try:
                with open(file_path) as f:
                    content = f.read()
                total_checked += 1
                self.validate_file_content(file_path, content)
            except FileNotFoundError:
                print(f"⚠️  File not found: {file_path}")

        print(f"Validated {total_checked} files")
        print()

        if self.errors:
            print("❌ BLOCKING ERRORS:")
            for error in self.errors:
                print(f"  {error}")
            print()
            return 1

        print("✅ VALIDATION PASSED - All claims valid")
        return 0

    def _should_validate_file(self, file_path: str) -> bool:
        """Check if file should be validated."""
        marketing_extensions = {'.md', '.html', '.txt', '.yaml', '.yml'}
        path = Path(file_path)
        return path.suffix in marketing_extensions


def main():
    """CLI entry point for claims validator."""
    if len(sys.argv) < 2:
        print("Usage: python claims_validator.py <file1> [file2] ...")
        sys.exit(1)

    files = sys.argv[1:]

    try:
        validator = ClaimsValidator()
        exit_code = validator.run_validation(files)
        sys.exit(exit_code)
    except Exception as e:
        print(f"❌ VALIDATOR ERROR: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
