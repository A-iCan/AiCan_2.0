#!/usr/bin/env python3
"""
Gemini Hypothesis Generator: Real API Integration for Phase 2

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
Purpose: Generate blackjack strategy hypotheses using Google Gemini API

**Key Features:**
- Real Gemini API integration (replaces mock simulation)
- Structured JSON hypothesis output
- Learning signal incorporation
- Error handling and retry logic
- Rate limiting and cost monitoring
"""

import json
import logging
import os
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import re

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='[GeminiHypothesisGen] %(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    logger.warning("google.generativeai not available - mock mode only")


@dataclass
class HypothesisGenerationConfig:
    """Configuration for hypothesis generation."""
    model_name: str = "gemini-2.5-flash"
    temperature: float = 0.7
    max_output_tokens: int = 4000
    top_p: float = 0.9
    top_k: int = 40


class GeminiHypothesisGenerator:
    """
    Generate blackjack strategy hypotheses using Google Gemini API.

    **Architecture:**
    - Uses Gemini 2.5 Flash for cost-effective generation
    - Structured prompts with learning signals
    - JSON output parsing with validation
    - Automatic retry on API failures
    """

    def __init__(
        self,
        model_name: str = "gemini-2.5-flash",
        config: Optional[HypothesisGenerationConfig] = None
    ):
        """
        Initialize Gemini hypothesis generator.

        Args:
            model_name: Gemini model to use (default: gemini-2.5-flash)
            config: Optional generation configuration
        """
        self.config = config or HypothesisGenerationConfig(model_name=model_name)
        self.model = None
        self.api_call_count = 0
        self.api_error_count = 0
        self.hypotheses_generated = 0

        if GENAI_AVAILABLE:
            self._initialize_gemini()
        else:
            logger.warning("Gemini API not available - generator will use mock mode")

    def _initialize_gemini(self) -> bool:
        """Initialize Gemini API with credentials."""
        try:
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key:
                logger.error("GEMINI_API_KEY environment variable not set")
                return False

            genai.configure(api_key=api_key)

            # Configure generation settings
            generation_config = {
                "temperature": self.config.temperature,
                "top_p": self.config.top_p,
                "top_k": self.config.top_k,
                "max_output_tokens": self.config.max_output_tokens,
            }

            self.model = genai.GenerativeModel(
                model_name=self.config.model_name,
                generation_config=generation_config
            )

            logger.info(f"✅ Gemini API initialized (model: {self.config.model_name})")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize Gemini API: {type(e).__name__}")
            return False

    def generate_batch(
        self,
        batch_size: int,
        learning_signals: Optional[Dict[str, Any]] = None,
        cycle: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Generate hypothesis batch using Gemini API.

        Args:
            batch_size: Number of hypotheses to generate
            learning_signals: Optional context from previous cycles
            cycle: Current generation cycle number

        Returns:
            List of structured hypothesis dictionaries
        """
        if not self.model:
            logger.warning("Gemini not available - using mock generation")
            return self._generate_mock_batch(batch_size, learning_signals, cycle)

        try:
            # For large batches (>5), split into multiple API calls to avoid safety blocks
            if batch_size > 5:
                logger.info(f"🔮 Large batch ({batch_size}) - splitting into multiple API calls...")
                all_hypotheses = []
                sub_batch_size = 5
                num_sub_batches = (batch_size + sub_batch_size - 1) // sub_batch_size

                for i in range(num_sub_batches):
                    current_batch_size = min(sub_batch_size, batch_size - len(all_hypotheses))
                    logger.info(f"   Calling Gemini API for sub-batch {i+1}/{num_sub_batches} ({current_batch_size} hypotheses)...")

                    sub_hypotheses = self._generate_single_batch(
                        current_batch_size,
                        learning_signals,
                        cycle,
                        sub_batch_id=i+1
                    )

                    if not sub_hypotheses or sub_hypotheses[0].get('source') != 'gemini':
                        logger.warning(f"   Sub-batch {i+1} failed - falling back to mock for entire batch")
                        return self._generate_mock_batch(batch_size, learning_signals, cycle)

                    all_hypotheses.extend(sub_hypotheses)

                logger.info(f"✅ Generated {len(all_hypotheses)} hypotheses from {num_sub_batches} API calls")
                self.hypotheses_generated += len(all_hypotheses)
                return all_hypotheses

            # For small batches (≤5), use single API call
            hypotheses = self._generate_single_batch(batch_size, learning_signals, cycle)

            if not hypotheses:
                logger.warning("Failed to parse hypotheses - falling back to mock")
                return self._generate_mock_batch(batch_size, learning_signals, cycle)

            self.hypotheses_generated += len(hypotheses)

            logger.info(f"✅ Generated {len(hypotheses)} hypotheses from Gemini")
            logger.info(f"   Total generated: {self.hypotheses_generated}")
            logger.info(f"   API calls: {self.api_call_count}, Errors: {self.api_error_count}")

            return hypotheses

        except Exception as e:
            self.api_error_count += 1
            logger.error(f"Gemini API error: {type(e).__name__}: {str(e)}")
            logger.warning("Falling back to mock generation")
            return self._generate_mock_batch(batch_size, learning_signals, cycle)

    def _generate_single_batch(
        self,
        batch_size: int,
        learning_signals: Optional[Dict[str, Any]],
        cycle: int,
        sub_batch_id: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Generate a single batch of hypotheses (≤5) using one Gemini API call.

        Args:
            batch_size: Number of hypotheses to generate (should be ≤5)
            learning_signals: Optional context from previous cycles
            cycle: Current generation cycle number
            sub_batch_id: Sub-batch number for ID generation

        Returns:
            List of structured hypothesis dictionaries
        """
        try:
            # Build prompt
            prompt = self._build_hypothesis_prompt(batch_size, learning_signals, cycle)

            # Call Gemini API
            start_time = time.time()
            response = self.model.generate_content(prompt)
            elapsed = time.time() - start_time
            self.api_call_count += 1

            # Check if response was blocked
            if not response.candidates:
                logger.error("Gemini response blocked - no candidates returned")
                return []

            candidate = response.candidates[0]
            if candidate.finish_reason != 1:  # 1 = STOP (success)
                logger.error(f"Gemini response blocked with finish_reason={candidate.finish_reason}")
                logger.error("   (2=SAFETY, 3=RECITATION, 4=OTHER)")
                return []

            # Parse response
            hypotheses = self._parse_gemini_response(response.text, batch_size, cycle)

            # Update hypothesis IDs to include sub-batch info
            if sub_batch_id > 1:
                for i, hyp in enumerate(hypotheses):
                    hyp["id"] = f"hyp_gemini_c{cycle}_b{sub_batch_id}_h{i+1:03d}"

            logger.info(f"   ✅ Sub-batch {sub_batch_id}: Parsed {len(hypotheses)} hypotheses in {elapsed:.2f}s")
            return hypotheses

        except Exception as e:
            self.api_error_count += 1
            logger.error(f"Gemini API error in single batch: {type(e).__name__}: {str(e)}")
            return []

    def _build_hypothesis_prompt(
        self,
        batch_size: int,
        learning_signals: Optional[Dict[str, Any]],
        cycle: int
    ) -> str:
        """Build structured prompt for Gemini."""

        learning_context = ""
        if learning_signals:
            learning_context = f"""
**Learning Signals from Previous Cycle:**
- Hypotheses Evaluated: {learning_signals.get('hypotheses_evaluated', 0)}
- Passed Both Gates: {learning_signals.get('hypotheses_passed', 0)}
- Passage Rate: {learning_signals.get('passage_rate', 0)*100:.1f}%
- Best Categories: {', '.join(learning_signals.get('patterns_discovered', {}).get('best_performing_categories', []))}
- Recommendations: {', '.join(learning_signals.get('recommendations_for_next_batch', []))}
"""
        else:
            learning_context = "**Learning Signals:** None (first cycle)"

        prompt = f"""You are Jules, an expert AI system for generating blackjack strategy hypotheses.

**Mission:** Generate {batch_size} novel blackjack strategy hypotheses for statistical testing.

**Context:**
- Cycle: {cycle}
- Target: Hypotheses that pass statistical gates (p < 0.01, Cohen's d > 0.15)
- Expected Improvement Range: 1-10% win rate increase per hypothesis
- Categories: hit/stand thresholds, pair splitting, doubling down, soft hands, dealer adaptations, bet adjustments

{learning_context}

**Requirements:**
1. Each hypothesis must be testable and specific
2. Focus on small, measurable improvements
3. Vary strategies across categories
4. Consider dealer up-card scenarios
5. Include rationale for each hypothesis

**Output Format (STRICT JSON ARRAY):**
```json
[
  {{
    "category": "hit_threshold_modifications",
    "description": "Hit on hard 16 vs dealer 10 instead of stand",
    "expected_improvement": "+0.025",
    "rationale": "Dealer 10 has 77% chance of making 17+, hitting minimizes losses",
    "parameters": {{
      "player_total": 16,
      "dealer_up_card": 10,
      "action_change": "hit_instead_of_stand"
    }}
  }},
  {{
    "category": "pair_splitting_rules",
    "description": "Split 8s vs dealer 9 instead of hit",
    "expected_improvement": "+0.018",
    "rationale": "Two hands of 8 have better EV than single hand of 16 vs 9",
    "parameters": {{
      "pair": 8,
      "dealer_up_card": 9,
      "action_change": "split_instead_of_hit"
    }}
  }}
]
```

**Generate exactly {batch_size} hypotheses now. Output ONLY the JSON array, no other text:**"""

        return prompt

    def _parse_gemini_response(
        self,
        response_text: str,
        batch_size: int,
        cycle: int
    ) -> List[Dict[str, Any]]:
        """
        Parse Gemini response into structured hypotheses.

        Args:
            response_text: Raw response from Gemini
            batch_size: Expected number of hypotheses
            cycle: Current cycle number

        Returns:
            List of structured hypothesis dictionaries
        """
        try:
            # Extract JSON array from response (may have markdown code fences)
            # Try with markdown fences first (more specific)
            json_match = re.search(r'```(?:json)?\s*(\[[\s\S]*?\])\s*```', response_text, re.DOTALL)
            if json_match:
                json_text = json_match.group(1)
                logger.debug("Found JSON with markdown fences")
            else:
                # Try to find raw JSON array (greedy match for full array)
                json_match = re.search(r'(\[[\s\S]*\])', response_text, re.DOTALL)
                if json_match:
                    json_text = json_match.group(1)
                    logger.debug("Found raw JSON array")
                else:
                    logger.error("No JSON array found in Gemini response")
                    logger.debug(f"Response text preview: {response_text[:200]}...")
                    return []

            # Parse JSON
            parsed_hypotheses = json.loads(json_text)

            if not isinstance(parsed_hypotheses, list):
                logger.error(f"Expected list, got {type(parsed_hypotheses)}")
                return []

            # Structure hypotheses for Phase 2
            hypotheses = []
            for i, hyp in enumerate(parsed_hypotheses[:batch_size]):
                structured_hyp = {
                    "id": f"hyp_gemini_c{cycle}_h{i+1:03d}",
                    "category": hyp.get("category", "unknown"),
                    "description": hyp.get("description", ""),
                    "expected_improvement": hyp.get("expected_improvement", "+0.01"),
                    "rationale": hyp.get("rationale", ""),
                    "parameters": hyp.get("parameters", {}),
                    "cycle": cycle,
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "source": "gemini",
                    "status": "pending_validation"
                }
                hypotheses.append(structured_hyp)

            logger.info(f"✅ Parsed {len(hypotheses)} hypotheses from Gemini")
            return hypotheses

        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {e}")
            logger.debug(f"Response text: {response_text[:500]}...")
            return []
        except Exception as e:
            logger.error(f"Unexpected parsing error: {type(e).__name__}: {e}")
            return []

    def _generate_mock_batch(
        self,
        batch_size: int,
        learning_signals: Optional[Dict[str, Any]],
        cycle: int
    ) -> List[Dict[str, Any]]:
        """
        Fallback mock generation when Gemini unavailable.
        (Same as Phase 2 simulation for compatibility)
        """
        logger.info(f"🎭 Mock generation: {batch_size} hypotheses")

        hypothesis_categories = [
            "hit_threshold_modifications",
            "pair_splitting_rules",
            "doubling_down_variations",
            "soft_hand_strategies",
            "dealer_up_card_adaptations",
            "bet_adjustment_rules"
        ]

        hypotheses = []
        for i in range(batch_size):
            category = hypothesis_categories[i % len(hypothesis_categories)]
            hyp = {
                "id": f"hyp_mock_c{cycle}_h{i+1:03d}",
                "category": category,
                "cycle": cycle,
                "description": f"Mock hypothesis: {category} variation {i+1}",
                "expected_improvement": f"+{(1 + (i % 10)) / 100:.3f}",
                "rationale": "Generated by mock system (Gemini unavailable)",
                "parameters": {"mock": True},
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "source": "mock",
                "learning_signals_applied": bool(learning_signals),
                "status": "pending_validation"
            }
            hypotheses.append(hyp)

        return hypotheses

    def get_metrics(self) -> Dict[str, Any]:
        """Get generator performance metrics."""
        return {
            "api_calls": self.api_call_count,
            "api_errors": self.api_error_count,
            "success_rate": f"{((self.api_call_count - self.api_error_count) / self.api_call_count * 100) if self.api_call_count > 0 else 0:.1f}%",
            "total_hypotheses_generated": self.hypotheses_generated,
            "average_batch_size": f"{self.hypotheses_generated / self.api_call_count:.1f}" if self.api_call_count > 0 else "0",
            "model": self.config.model_name,
            "gemini_available": GENAI_AVAILABLE and self.model is not None
        }


def main():
    """Test Gemini hypothesis generator."""
    print("=" * 70)
    print("GEMINI HYPOTHESIS GENERATOR - TEST")
    print("=" * 70)

    generator = GeminiHypothesisGenerator()

    print("\n1. Generate Test Batch (5 hypotheses)")
    hypotheses = generator.generate_batch(batch_size=5, cycle=1)

    print(f"\n✅ Generated {len(hypotheses)} hypotheses:")
    for hyp in hypotheses:
        print(f"\n   ID: {hyp['id']}")
        print(f"   Category: {hyp['category']}")
        print(f"   Description: {hyp['description']}")
        print(f"   Expected: {hyp['expected_improvement']}")
        print(f"   Source: {hyp['source']}")

    print("\n2. Generator Metrics")
    metrics = generator.get_metrics()
    print(json.dumps(metrics, indent=2))

    print("\n✅ Test complete")


if __name__ == "__main__":
    main()
