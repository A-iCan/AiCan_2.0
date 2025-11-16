"""
ProductAgent: Content and Specification Orchestrator (H59).

This agent translates core data (Product Specs) into monetizable
customer-facing content (Documentation, Marketing Copy) using
Google Cloud Vertex AI to maximize subscription value.

It acts as the "Content Factory" for the Read project integration.
"""

import os
import yaml
from pathlib import Path
from typing import Optional
from .tools.content_generator import ContentGenerator
from .tools.spec_validator import SpecValidator

# Define paths for data grounding
PRODUCT_SPEC_PATH = Path("data/product_spec.yaml")

class ProductAgent:
    def __init__(
        self,
        config_path: str = "config/product_agent_config.yaml",
        project_id: Optional[str] = None,
        location: str = "us-central1"
    ):
        """
        Initialize ProductAgent with Vertex AI integration.

        Args:
            config_path: Path to agent configuration file
            project_id: GCP project ID (defaults to GCP_PROJECT_ID env var)
            location: GCP region for Vertex AI (default: us-central1)
        """
        print(f"[ProductAgent] Initializing...")

        # GCP configuration
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID")
        self.location = location

        # Load core product specifications for data-grounding
        self.specs = self.load_product_spec()

        # Initialize modular tools with Vertex AI
        self.generator = ContentGenerator(
            self.specs,
            project_id=self.project_id,
            location=self.location
        )
        self.validator = SpecValidator()

        print("[ProductAgent] Tools and specs initialized.")

    def load_product_spec(self):
        """Loads canonical product specification data for grounding."""
        try:
            with open(PRODUCT_SPEC_PATH, 'r') as f:
                # Load only first document (valid products), ignore test data in subsequent documents
                documents = list(yaml.safe_load_all(f))
                data = documents[0] if documents else {}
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
