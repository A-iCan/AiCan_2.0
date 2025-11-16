"""
ContentGenerator Tool - Generates monetizable content from product specifications.

This tool transforms raw product data into customer-facing assets using
Google Cloud Vertex AI (Gemini models) to maximize subscription value.

Architecture:
- Uses Vertex AI (not Google AI Studio) for GCP quota management
- Gemini 1.5 Flash for cost optimization
- Falls back to template-based generation if API unavailable
- Supports both service account and Application Default Credentials
"""

import os
import json
from typing import Optional

class ContentGenerator:
    def __init__(self, product_specs: dict, project_id: Optional[str] = None, location: str = "us-central1"):
        """
        Initialize the ContentGenerator with Vertex AI integration.

        Args:
            product_specs: Dictionary of product specifications for grounding.
            project_id: GCP project ID (defaults to GCP_PROJECT_ID env var)
            location: GCP region for Vertex AI (default: us-central1)
        """
        self.specs = product_specs
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID")
        self.location = location
        self.model_name = "gemini-1.5-flash-002"  # Latest, cheapest Gemini model

        # Initialize Vertex AI client
        self.vertexai_available = False
        self.model = None

        try:
            import vertexai
            from vertexai.generative_models import GenerativeModel

            # Initialize Vertex AI with project
            vertexai.init(project=self.project_id, location=self.location)
            self.model = GenerativeModel(self.model_name)
            self.vertexai_available = True
            print(f"[ContentGenerator] Initialized with Vertex AI (project={self.project_id}, model={self.model_name})")

        except ImportError:
            print("[ContentGenerator] WARNING: vertexai not installed. Install with: pip install google-cloud-aiplatform")
            print("[ContentGenerator] Falling back to template-based generation.")
        except Exception as e:
            print(f"[ContentGenerator] WARNING: Vertex AI init failed ({e}). Using template fallback.")

        if not self.vertexai_available:
            print("[ContentGenerator] Initialized with template-based generation (no LLM).")

    def generate_marketing_copy(self, spec: dict) -> dict:
        """
        Generate marketing copy from a product specification using Vertex AI.

        Args:
            spec: Product specification dictionary with 'features' and 'price'.

        Returns:
            Dictionary containing generated marketing copy.
        """
        print("[ContentGenerator] Generating marketing copy...")

        features = spec.get('features', [])
        price = spec.get('price', 'N/A')
        category = spec.get('category', 'Product')
        description = spec.get('description', '')

        # Use Vertex AI if available
        if self.vertexai_available and self.model:
            try:
                prompt = f"""You are a professional marketing copywriter. Generate compelling marketing copy for the following product.

Product Category: {category}
Description: {description}
Features: {', '.join(features)}
Price: ${price}

Generate a JSON response with these fields:
- headline: An attention-grabbing headline (max 15 words)
- body: Compelling body copy highlighting benefits (2-3 sentences, max 100 words)
- cta: A clear call-to-action (max 8 words)

Keep it professional, benefit-focused, and action-oriented. Output ONLY valid JSON, no markdown code blocks."""

                response = self.model.generate_content(prompt)
                result_text = response.text.strip()

                # Parse JSON response (handle potential markdown wrapping)
                if result_text.startswith("```json"):
                    result_text = result_text.split("```json")[1].split("```")[0].strip()
                elif result_text.startswith("```"):
                    result_text = result_text.split("```")[1].split("```")[0].strip()

                marketing_copy = json.loads(result_text)
                print(f"[ContentGenerator] Marketing copy generated via Vertex AI: {len(marketing_copy.get('body', ''))} chars")
                return marketing_copy

            except Exception as e:
                print(f"[ContentGenerator] Vertex AI call failed ({e}), falling back to template...")

        # Fallback: Template-based generation
        marketing_copy = {
            "headline": f"Transform Your Business with {category}",
            "body": f"Experience {', '.join(features[:3])} and more. Our {category.lower()} solution delivers results you can measure. {description}",
            "cta": f"Get Started for ${price}"
        }

        print(f"[ContentGenerator] Marketing copy generated (template): {len(marketing_copy['body'])} chars")
        return marketing_copy

    def generate_documentation(self, spec: dict) -> dict:
        """
        Generate technical documentation from a product specification using Vertex AI.

        Args:
            spec: Product specification dictionary.

        Returns:
            Dictionary containing generated documentation sections.
        """
        print("[ContentGenerator] Generating documentation...")

        features = spec.get('features', [])
        category = spec.get('category', 'Product')
        description = spec.get('description', '')
        price = spec.get('price', 'N/A')

        # Use Vertex AI if available
        if self.vertexai_available and self.model:
            try:
                prompt = f"""You are a technical documentation writer. Generate clear, professional documentation for the following product.

Product Category: {category}
Description: {description}
Features: {', '.join(features)}
Price: ${price}

Generate a JSON response with these fields:
- overview: A clear overview of what the product does (2-3 sentences)
- features: An array of objects, each with "name" and "description" fields for each feature
- getting_started: A brief getting started guide (3-5 bullet points as a single string)

Keep it clear, technical, and user-focused. Output ONLY valid JSON, no markdown code blocks."""

                response = self.model.generate_content(prompt)
                result_text = response.text.strip()

                # Parse JSON response (handle potential markdown wrapping)
                if result_text.startswith("```json"):
                    result_text = result_text.split("```json")[1].split("```")[0].strip()
                elif result_text.startswith("```"):
                    result_text = result_text.split("```")[1].split("```")[0].strip()

                documentation = json.loads(result_text)
                print(f"[ContentGenerator] Documentation generated via Vertex AI: {len(documentation.get('features', []))} feature sections")
                return documentation

            except Exception as e:
                print(f"[ContentGenerator] Vertex AI call failed ({e}), falling back to template...")

        # Fallback: Template-based generation
        documentation = {
            "overview": f"{description} This {category.lower()} solution provides {len(features)} core capabilities designed to streamline your workflow and improve productivity.",
            "features": [
                {
                    "name": feat,
                    "description": f"Comprehensive {feat.lower()} functionality with enterprise-grade reliability and performance."
                }
                for feat in features
            ],
            "getting_started": f"1. Sign up for a plan starting at ${price}\n2. Configure your environment\n3. Integrate with your existing systems\n4. Start using {', '.join(features[:2])} immediately\n5. Access our support team for assistance"
        }

        print(f"[ContentGenerator] Documentation generated (template): {len(documentation['features'])} sections")
        return documentation
