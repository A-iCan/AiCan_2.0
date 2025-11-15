"""
ProductAgent: Content and Specification Orchestrator (H59).

This agent translates core data (Product Specs) into monetizable
customer-facing content (Documentation, Marketing Copy).
It acts as the "Content Factory" for the Read project integration.
"""

import yaml
from pathlib import Path
from .tools.content_generator import ContentGenerator
from .tools.spec_validator import SpecValidator

# Define paths for data grounding
PRODUCT_SPEC_PATH = Path("data/product_spec.yaml")

class ProductAgent:
    def __init__(self, config_path: str = "config/product_agent_config.yaml"):
        print(f"[ProductAgent] Initializing...")

        # Load core product specifications for data-grounding
        self.specs = self.load_product_spec()

        # Initialize modular tools
        self.generator = ContentGenerator(self.specs)
        self.validator = SpecValidator()

        print("[ProductAgent] Tools and specs initialized.")

    def load_product_spec(self):
        """Loads canonical product specification data for grounding."""
        try:
            with open(PRODUCT_SPEC_PATH, 'r') as f:
                data = yaml.safe_load(f)
            print(f"[ProductAgent] Grounding specs loaded from {PRODUCT_SPEC_PATH}.")
            return data
        except Exception as e:
            print(f"[ProductAgent] CRITICAL: Failed to load product specs. Error: {e}")
            return {"default_product": {"features": ["None"], "price": 0}}

    def run_content_workflow(self, product_id: str, content_type: str):
        """
        Orchestrates the content generation workflow.
        1. Validates the specification.
        2. Generates the requested content (e.g., marketing copy, documentation).
        """
        print(f"\n[ProductAgent] Starting workflow for product: {product_id}, type: {content_type}")

        spec = self.specs.get(product_id)
        if not spec:
            print(f"[ProductAgent] Workflow END. Product '{product_id}' not found.")
            return {"error": "Product not found"}

        # 1. Validate Specification (Guardrail for content quality)
        if not self.validator.validate_spec(spec):
            print(f"[ProductAgent] Workflow END. Specification failed validation.")
            return {"error": "Specification failed validation"}

        # 2. Generate Content (The monetization step)
        if content_type.lower() == 'marketing':
            draft = self.generator.generate_marketing_copy(spec)
        elif content_type.lower() == 'documentation':
            draft = self.generator.generate_documentation(spec)
        else:
            draft = {"error": "Invalid content type requested"}

        print(f"[ProductAgent] Workflow END. Content generated.")
        return {"product_id": product_id, "content_type": content_type, "draft": draft}

if __name__ == "__main__":
    # Self-test setup
    try:
        import os
        os.makedirs('config', exist_ok=True)
        os.makedirs('data', exist_ok=True)
        with open(PRODUCT_SPEC_PATH, 'w') as f:
            yaml.dump({
                "product_alpha": {"features": ["AI storybook", "Bus v3"], "price": 49},
                "product_beta": {"features": ["Simple chat"], "price": 10}
            }, f)
        print("Created dummy product spec for self-test.")
    except Exception as e:
        print(f"Self-test setup failed: {e}")

    # The agent will run, but the tools (stubs) will print placeholder messages
    agent = ProductAgent()
    agent.run_content_workflow("product_alpha", "documentation")
    print("--- [ProductAgent Self-Test Complete] ---")
