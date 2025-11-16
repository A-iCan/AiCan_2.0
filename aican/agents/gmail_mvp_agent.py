#!/usr/bin/env python3
"""
Gmail MVP Agent - Simple Email Generation for Manual Service Delivery
======================================================================

PURPOSE: Generate revenue FAST with minimal infrastructure.

This is a deliberately simple agent that:
- Generates email responses/drafts on demand
- Tracks usage and costs for billing
- Runs locally (no complex deployment needed)
- Enables manual service delivery model

MONETIZATION MODEL:
- Beta pricing: $49/month
- Manual delivery: You receive requests, run agent, send results
- Billing: Track usage, invoice via PayPal/Venmo
- Scale: Only add automation after 5+ paying customers

PHILOSOPHY:
"Revenue first, automation second" - Don't build what you can manually deliver.

Based on existing AiCan infrastructure:
- Reuses: LLMClient (cost tracking), configuration patterns
- Skips: Gmail OAuth, auto-send, complex workflows (for now)
- Focus: Core value delivery with usage tracking

Author: AiCan Team
Date: 2025-11-16
Version: 0.1.0 (MVP)
"""

import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, List, Literal

# Reuse existing infrastructure
from aican.runtime.llm_client import LLMClient, LLMResponse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ==================== DATA MODELS ====================

@dataclass
class EmailRequest:
    """Customer's email generation request"""
    customer_id: str
    request_type: Literal["sales_followup", "cold_outreach", "response", "custom"]
    context: str  # The background/context for the email
    recipient: Optional[str] = None  # Who the email is to
    tone: Literal["professional", "friendly", "casual", "formal"] = "professional"
    length: Literal["short", "medium", "long"] = "medium"

    # Optional details
    previous_conversation: Optional[str] = None
    key_points: Optional[List[str]] = None
    call_to_action: Optional[str] = None


@dataclass
class EmailResult:
    """Generated email with metadata"""
    request_id: str
    customer_id: str
    generated_email: str

    # Usage tracking for billing
    model_used: str
    tokens_used: int
    cost_usd: float
    generation_time_ms: int

    # Quality metrics
    confidence_score: float
    timestamp: str

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class UsageSummary:
    """Usage summary for billing"""
    customer_id: str
    period_start: str
    period_end: str
    total_requests: int
    total_tokens: int
    total_cost_usd: float
    requests: List[Dict]  # List of EmailResult.to_dict()


# ==================== GMAIL MVP AGENT ====================

class GmailMVPAgent:
    """
    Minimal viable product for email generation service.

    Design principles:
    1. Simple: No complex workflows, just generate emails
    2. Trackable: Log every request for billing
    3. Cost-aware: Use appropriate models for quality/cost balance
    4. Manual-friendly: Easy to run from CLI
    """

    def __init__(
        self,
        usage_log_path: str = "data/usage_logs",
        model: str = "claude-3-5-sonnet-20241022",
        api_key: Optional[str] = None
    ):
        """
        Initialize Gmail MVP Agent.

        Args:
            usage_log_path: Directory to store usage logs (for billing)
            model: Claude model to use (default: Sonnet for quality/cost balance)
            api_key: Anthropic API key (or set ANTHROPIC_API_KEY env var)
        """
        self.usage_log_path = Path(usage_log_path)
        self.usage_log_path.mkdir(parents=True, exist_ok=True)

        # Initialize LLM client (reuses existing infrastructure)
        self.llm = LLMClient(
            provider="anthropic",
            model=model,
            api_key=api_key
        )

        logger.info(f"GmailMVPAgent initialized")
        logger.info(f"Model: {model}")
        logger.info(f"Usage logs: {self.usage_log_path}")

    def generate_email(self, request: EmailRequest) -> EmailResult:
        """
        Generate email based on request.

        This is the core value delivery - everything else is tracking.
        """
        import time
        start_time = time.time()
        request_id = f"req_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        logger.info(f"[{request_id}] Generating {request.request_type} email for {request.customer_id}")

        # Build prompt based on request type
        prompt = self._build_prompt(request)

        # Generate email using LLM
        try:
            response = self.llm.complete(
                messages=[{"role": "user", "content": prompt}],
                max_tokens=self._get_max_tokens(request.length),
                temperature=0.7
            )

            generation_time_ms = int((time.time() - start_time) * 1000)

            # Create result with tracking data
            result = EmailResult(
                request_id=request_id,
                customer_id=request.customer_id,
                generated_email=response.content,
                model_used=response.model,
                tokens_used=response.usage.total_tokens,
                cost_usd=response.usage.cost_usd,
                generation_time_ms=generation_time_ms,
                confidence_score=self._estimate_confidence(response),
                timestamp=datetime.now().isoformat()
            )

            # Log usage for billing
            self._log_usage(result)

            logger.info(f"[{request_id}] Generated successfully")
            logger.info(f"[{request_id}] Cost: ${result.cost_usd:.4f} | Tokens: {result.tokens_used}")

            return result

        except Exception as e:
            logger.error(f"[{request_id}] Generation failed: {e}")
            raise

    def _build_prompt(self, request: EmailRequest) -> str:
        """Build prompt based on request type and context"""

        # Base prompt templates for different request types
        templates = {
            "sales_followup": """You are writing a sales follow-up email after a recent conversation.

Context: {context}

Recipient: {recipient}
Tone: {tone}
Length: {length}

{previous_conv}
{key_points}
{cta}

Write a {tone} email that:
1. References the previous conversation naturally
2. Adds value (insights, resources, or next steps)
3. Is authentic and not pushy
4. Has a clear but gentle call-to-action
5. Is appropriate for {length} length

Generate ONLY the email body (no subject line, no signature block).""",

            "cold_outreach": """You are writing a cold outreach email.

Context: {context}

Recipient: {recipient}
Tone: {tone}
Length: {length}

{key_points}
{cta}

Write a {tone} cold email that:
1. Grabs attention in the first sentence
2. Shows you've researched the recipient
3. Clearly explains the value proposition
4. Respects their time (keep it concise)
5. Has a low-friction call-to-action

Generate ONLY the email body (no subject line, no signature block).""",

            "response": """You are writing a response to an email.

Context: {context}

Original message: {previous_conv}

Recipient: {recipient}
Tone: {tone}
Length: {length}

{key_points}
{cta}

Write a {tone} response that:
1. Addresses all points from the original email
2. Is clear and actionable
3. Maintains appropriate tone
4. Provides next steps if needed

Generate ONLY the email body (no subject line, no signature block).""",

            "custom": """You are writing a professional email.

Context: {context}

Recipient: {recipient}
Tone: {tone}
Length: {length}

{key_points}
{cta}

Write a {tone} email based on the context provided.

Generate ONLY the email body (no subject line, no signature block)."""
        }

        template = templates.get(request.request_type, templates["custom"])

        # Fill in template
        return template.format(
            context=request.context,
            recipient=request.recipient or "the recipient",
            tone=request.tone,
            length=request.length,
            previous_conv=f"\nPrevious conversation:\n{request.previous_conversation}" if request.previous_conversation else "",
            key_points=f"\nKey points to include:\n- " + "\n- ".join(request.key_points) if request.key_points else "",
            cta=f"\nDesired call-to-action: {request.call_to_action}" if request.call_to_action else ""
        )

    def _get_max_tokens(self, length: str) -> int:
        """Get max tokens based on desired length"""
        return {
            "short": 300,
            "medium": 600,
            "long": 1000
        }.get(length, 600)

    def _estimate_confidence(self, response: LLMResponse) -> float:
        """
        Estimate confidence in generated email.

        Simple heuristic: longer responses with normal finish_reason = higher confidence
        In production, could use more sophisticated metrics.
        """
        if response.finish_reason == "end_turn" or response.finish_reason == "stop":
            # Normal completion
            if response.usage.output_tokens > 100:
                return 0.9
            return 0.75
        return 0.6  # Truncated or error

    def _log_usage(self, result: EmailResult):
        """Log usage for billing purposes"""
        log_file = self.usage_log_path / f"{result.customer_id}.jsonl"

        with open(log_file, "a") as f:
            json.dump(result.to_dict(), f)
            f.write("\n")

        logger.debug(f"Usage logged to {log_file}")

    def get_customer_usage(
        self,
        customer_id: str,
        period_start: Optional[str] = None,
        period_end: Optional[str] = None
    ) -> UsageSummary:
        """
        Get usage summary for a customer (for billing).

        Args:
            customer_id: Customer identifier
            period_start: ISO format start date (default: beginning of current month)
            period_end: ISO format end date (default: now)
        """
        log_file = self.usage_log_path / f"{customer_id}.jsonl"

        if not log_file.exists():
            return UsageSummary(
                customer_id=customer_id,
                period_start=period_start or datetime.now().strftime("%Y-%m-01"),
                period_end=period_end or datetime.now().isoformat(),
                total_requests=0,
                total_tokens=0,
                total_cost_usd=0.0,
                requests=[]
            )

        # Read usage log
        requests = []
        with open(log_file, "r") as f:
            for line in f:
                requests.append(json.loads(line))

        # Filter by date range if specified
        if period_start or period_end:
            filtered = []
            for req in requests:
                req_time = datetime.fromisoformat(req["timestamp"])
                if period_start and req_time < datetime.fromisoformat(period_start):
                    continue
                if period_end and req_time > datetime.fromisoformat(period_end):
                    continue
                filtered.append(req)
            requests = filtered

        # Calculate totals
        total_requests = len(requests)
        total_tokens = sum(r["tokens_used"] for r in requests)
        total_cost = sum(r["cost_usd"] for r in requests)

        return UsageSummary(
            customer_id=customer_id,
            period_start=period_start or requests[0]["timestamp"] if requests else datetime.now().isoformat(),
            period_end=period_end or datetime.now().isoformat(),
            total_requests=total_requests,
            total_tokens=total_tokens,
            total_cost_usd=total_cost,
            requests=requests
        )


# ==================== CLI INTERFACE ====================

def main():
    """Simple CLI for manual service delivery"""
    import argparse

    parser = argparse.ArgumentParser(description="Gmail MVP Agent - Email Generation Service")
    parser.add_argument("--customer-id", required=True, help="Customer ID for billing")
    parser.add_argument("--type", choices=["sales_followup", "cold_outreach", "response", "custom"],
                       default="sales_followup", help="Email type")
    parser.add_argument("--context", required=True, help="Email context/background")
    parser.add_argument("--recipient", help="Email recipient")
    parser.add_argument("--tone", choices=["professional", "friendly", "casual", "formal"],
                       default="professional", help="Email tone")
    parser.add_argument("--length", choices=["short", "medium", "long"],
                       default="medium", help="Email length")
    parser.add_argument("--usage", action="store_true", help="Show usage summary instead of generating")

    args = parser.parse_args()

    # Initialize agent
    agent = GmailMVPAgent()

    if args.usage:
        # Show usage summary
        summary = agent.get_customer_usage(args.customer_id)
        print("\n" + "="*60)
        print(f"USAGE SUMMARY: {summary.customer_id}")
        print("="*60)
        print(f"Period: {summary.period_start} to {summary.period_end}")
        print(f"Total requests: {summary.total_requests}")
        print(f"Total tokens: {summary.total_tokens:,}")
        print(f"Total cost: ${summary.total_cost_usd:.4f}")
        print(f"\nMonthly subscription: $49.00")
        print(f"AI cost (to you): ${summary.total_cost_usd:.4f}")
        print(f"Net margin: ${49.00 - summary.total_cost_usd:.2f} ({((49.00 - summary.total_cost_usd) / 49.00 * 100):.1f}%)")
        print("="*60)
    else:
        # Generate email
        request = EmailRequest(
            customer_id=args.customer_id,
            request_type=args.type,
            context=args.context,
            recipient=args.recipient,
            tone=args.tone,
            length=args.length
        )

        result = agent.generate_email(request)

        # Display result
        print("\n" + "="*60)
        print("GENERATED EMAIL")
        print("="*60)
        print(result.generated_email)
        print("\n" + "="*60)
        print("METADATA")
        print("="*60)
        print(f"Request ID: {result.request_id}")
        print(f"Customer: {result.customer_id}")
        print(f"Model: {result.model_used}")
        print(f"Tokens: {result.tokens_used}")
        print(f"Cost: ${result.cost_usd:.4f}")
        print(f"Time: {result.generation_time_ms}ms")
        print(f"Confidence: {result.confidence_score:.2f}")
        print("="*60)


if __name__ == "__main__":
    main()
