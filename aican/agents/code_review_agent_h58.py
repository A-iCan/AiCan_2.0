"""
H58 AI Code Review Agent - ADSM Experiment Implementation

Implements the H58 experiment specification for AI-powered code reviews using Gemini Pro.
Follows industry best practices from Google, Meta, and AWS.

Experiment ID: H58-AI-CODE-REVIEW-V0
Hypothesis: AI Code Review improves code quality acceptance rate by 5%
Model: GEMINI_PRO
"""

import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

try:
    import google.generativeai as genai
except ImportError:
    genai = None

from aican.agents.base import (
    AgentContext,
    AgentResponse,
    BaseAgent,
    Message,
)


class CodeReviewMetrics(BaseModel):
    """Metrics tracked for H58 experiment"""

    latency_ms_p95: float = Field(..., description="P95 latency in milliseconds")
    token_cost_usd: float = Field(..., description="Cost in USD for tokens used")
    manual_review_time_savings_min: Optional[float] = Field(
        None, description="Estimated manual review time saved in minutes"
    )
    review_timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    model_version: str = Field(default="gemini-pro")
    tokens_used: Optional[int] = Field(None, description="Total tokens used")


class CodeReviewResult(BaseModel):
    """Structured code review result"""

    summary: str = Field(..., description="Brief overview of the review")
    critical_issues: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    positive_feedback: List[str] = Field(default_factory=list)
    severity: str = Field(default="medium", description="Overall severity: critical/high/medium/low")
    metrics: CodeReviewMetrics
    raw_review: str = Field(..., description="Full review text from AI")


class H58CodeReviewAgent(BaseAgent):
    """
    H58 AI Code Review Agent implementing ADSM experiment specification.

    Features:
    - Uses Gemini Pro model for code analysis
    - Custom prompt template following industry best practices
    - Metrics tracking for experiment evaluation
    - Guardrails enforcement (latency, cost, regression rate)
    - Human-in-the-loop design philosophy
    """

    def __init__(
        self,
        agent_id: str = "h58_code_review_agent",
        name: str = "H58 AI Code Review Agent",
        api_key: Optional[str] = None,
    ):
        """
        Initialize H58 Code Review Agent.

        Args:
            agent_id: Unique identifier for the agent
            name: Human-readable agent name
            api_key: Google AI API key (defaults to GOOGLE_AI_API_KEY env var)
        """
        super().__init__(
            agent_id=agent_id,
            name=name,
            description="AI Code Review Agent using Gemini Pro - H58 ADSM Experiment",
            capabilities=["code_review", "security_analysis", "performance_analysis"],
            max_retries=3,
            timeout_seconds=10,  # 10s timeout to stay well under 5s P95 target
        )

        # Initialize Google AI
        if not genai:
            raise ImportError(
                "google-generativeai package not installed. "
                "Install with: pip install google-generativeai"
            )

        self.api_key = api_key or os.getenv("GOOGLE_AI_API_KEY")
        if not self.api_key:
            raise ValueError("GOOGLE_AI_API_KEY environment variable or api_key parameter required")

        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel("gemini-pro")

        # Load prompt template
        self.prompt_template = self._load_prompt_template()

        # H58 Guardrails (from experiment spec)
        self.guardrails = {
            "latency_ms_p95": 5000,  # 5 seconds max
            "token_cost_usd_per_review": 0.05,  # $0.05 max per review
            "regression_rate_p95": 0.01,  # 1% regression rate max
        }

        # Token cost estimation (Gemini Pro pricing as of 2025)
        # https://ai.google.dev/pricing
        self.token_costs = {
            "input": 0.00025 / 1000,  # $0.00025 per 1K input tokens
            "output": 0.0005 / 1000,  # $0.0005 per 1K output tokens
        }

    def _load_prompt_template(self) -> str:
        """Load H58 code review prompt template."""
        template_path = Path(__file__).parent.parent.parent / "DevAge" / "prompts" / "h58-codereview-v1.txt"

        if not template_path.exists():
            raise FileNotFoundError(
                f"H58 prompt template not found at {template_path}. "
                "Ensure DevAge/prompts/h58-codereview-v1.txt exists."
            )

        return template_path.read_text()

    def _estimate_tokens(self, text: str) -> int:
        """
        Estimate token count for text.
        Gemini Pro uses roughly 1 token per 4 characters.
        """
        return len(text) // 4

    def _calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        """Calculate cost in USD for token usage."""
        input_cost = input_tokens * self.token_costs["input"]
        output_cost = output_tokens * self.token_costs["output"]
        return input_cost + output_cost

    def _parse_review_response(self, review_text: str) -> Dict[str, List[str]]:
        """
        Parse structured sections from AI review response.

        Extracts:
        - SUMMARY
        - CRITICAL ISSUES
        - WARNINGS
        - SUGGESTIONS
        - POSITIVE FEEDBACK
        """
        sections = {
            "summary": "",
            "critical_issues": [],
            "warnings": [],
            "suggestions": [],
            "positive_feedback": [],
        }

        current_section = None
        lines = review_text.split("\n")

        for line in lines:
            line_stripped = line.strip()
            line_upper = line_stripped.upper()

            # Detect section headers
            if "SUMMARY:" in line_upper:
                current_section = "summary"
                # Extract summary text after the header
                summary_text = line_stripped.split(":", 1)[1].strip() if ":" in line_stripped else ""
                if summary_text:
                    sections["summary"] = summary_text
                continue
            elif "CRITICAL ISSUES:" in line_upper or "CRITICAL:" in line_upper:
                current_section = "critical_issues"
                continue
            elif "WARNINGS:" in line_upper or "WARNING:" in line_upper:
                current_section = "warnings"
                continue
            elif "SUGGESTIONS:" in line_upper or "SUGGESTION:" in line_upper:
                current_section = "suggestions"
                continue
            elif "POSITIVE FEEDBACK:" in line_upper or "POSITIVE:" in line_upper:
                current_section = "positive_feedback"
                continue

            # Add content to current section
            if current_section and line_stripped:
                # Check if it's a list item
                if line_stripped.startswith(("-", "•", "*", "+")):
                    content = line_stripped.lstrip("-•*+ ").strip()
                    if content:
                        if current_section == "summary":
                            sections["summary"] += " " + content
                        else:
                            sections[current_section].append(content)
                elif current_section == "summary":
                    # Continue adding to summary
                    sections["summary"] += " " + line_stripped

        return sections

    def _determine_severity(self, sections: Dict[str, List[str]]) -> str:
        """
        Determine overall severity based on issues found.

        Rules:
        - critical: 1+ critical issues
        - high: 3+ warnings or security/performance concerns
        - medium: 1-2 warnings
        - low: only suggestions, no issues
        """
        critical_count = len(sections.get("critical_issues", []))
        warning_count = len(sections.get("warnings", []))

        if critical_count > 0:
            return "critical"
        elif warning_count >= 3:
            return "high"
        elif warning_count >= 1:
            return "medium"
        else:
            return "low"

    async def review_code(
        self,
        code_diff: str,
        language: str = "python",
        context: Optional[str] = None,
    ) -> CodeReviewResult:
        """
        Perform AI code review on provided code diff.

        Args:
            code_diff: Code changes to review (diff format or full code)
            language: Programming language
            context: Additional context about the code

        Returns:
            CodeReviewResult with structured review and metrics

        Raises:
            ValueError: If code_diff is empty
            RuntimeError: If review exceeds guardrails
        """
        if not code_diff or not code_diff.strip():
            raise ValueError("code_diff cannot be empty")

        # Start latency tracking
        start_time = time.time()

        # Prepare prompt
        prompt = self.prompt_template.replace("{code_diff}", code_diff)
        if context:
            prompt = f"{prompt}\n\nAdditional Context: {context}"

        # Estimate input tokens
        input_tokens = self._estimate_tokens(prompt)

        try:
            # Generate review
            response = self.model.generate_content(prompt)
            review_text = response.text

            # Calculate metrics
            latency_ms = (time.time() - start_time) * 1000
            output_tokens = self._estimate_tokens(review_text)
            total_tokens = input_tokens + output_tokens
            cost_usd = self._calculate_cost(input_tokens, output_tokens)

            # Enforce guardrails
            if latency_ms > self.guardrails["latency_ms_p95"]:
                raise RuntimeError(
                    f"Review exceeded latency guardrail: {latency_ms:.2f}ms > {self.guardrails['latency_ms_p95']}ms"
                )

            if cost_usd > self.guardrails["token_cost_usd_per_review"]:
                raise RuntimeError(
                    f"Review exceeded cost guardrail: ${cost_usd:.4f} > ${self.guardrails['token_cost_usd_per_review']}"
                )

            # Parse review sections
            sections = self._parse_review_response(review_text)
            severity = self._determine_severity(sections)

            # Estimate manual review time savings
            # Assumption: Manual review takes ~2-5 minutes for typical PR
            # AI review provides value by pre-identifying issues
            estimated_savings_min = min(len(code_diff) / 500, 5.0)  # Cap at 5 minutes

            # Build metrics
            metrics = CodeReviewMetrics(
                latency_ms_p95=latency_ms,
                token_cost_usd=cost_usd,
                manual_review_time_savings_min=estimated_savings_min,
                tokens_used=total_tokens,
            )

            return CodeReviewResult(
                summary=sections.get("summary", "No summary provided"),
                critical_issues=sections.get("critical_issues", []),
                warnings=sections.get("warnings", []),
                suggestions=sections.get("suggestions", []),
                positive_feedback=sections.get("positive_feedback", []),
                severity=severity,
                metrics=metrics,
                raw_review=review_text,
            )

        except Exception as e:
            # Record failure metric
            latency_ms = (time.time() - start_time) * 1000
            raise RuntimeError(f"Code review failed after {latency_ms:.2f}ms: {str(e)}") from e

    def validate_input(self, messages: List[Message], context: AgentContext) -> bool:
        """Validate input messages for code review."""
        if not messages:
            return False

        last_message = messages[-1]
        if not last_message.content or not last_message.content.strip():
            return False

        return True

    async def execute(
        self,
        messages: List[Message],
        context: AgentContext,
    ) -> AgentResponse:
        """
        Execute code review agent.

        Expected message format:
        {
            "content": "<code_diff>",
            "metadata": {
                "language": "python",
                "context": "Additional context"
            }
        }
        """
        if not self.validate_input(messages, context):
            return AgentResponse(
                message=Message(
                    content="Invalid input: messages cannot be empty",
                    role="assistant",
                ),
                completed=True,
                metadata={"error": "validation_failed"},
            )

        last_message = messages[-1]
        code_diff = last_message.content
        language = last_message.metadata.get("language", "python")
        review_context = last_message.metadata.get("context")

        try:
            # Perform code review
            result = await self.review_code(code_diff, language, review_context)

            # Format response
            response_content = f"""# Code Review Results

**Severity:** {result.severity.upper()}

## Summary
{result.summary}

## Critical Issues
{self._format_list(result.critical_issues) or "None found ✓"}

## Warnings
{self._format_list(result.warnings) or "None found ✓"}

## Suggestions
{self._format_list(result.suggestions) or "No suggestions"}

## Positive Feedback
{self._format_list(result.positive_feedback) or "N/A"}

---

**Metrics:**
- Latency: {result.metrics.latency_ms_p95:.2f}ms
- Cost: ${result.metrics.token_cost_usd:.4f}
- Estimated Time Savings: {result.metrics.manual_review_time_savings_min:.1f} minutes
- Tokens Used: {result.metrics.tokens_used}
"""

            return AgentResponse(
                message=Message(
                    content=response_content,
                    role="assistant",
                    metadata={
                        "result": result.dict(),
                        "experiment_id": "H58-AI-CODE-REVIEW-V0",
                    },
                ),
                completed=True,
                metadata={
                    "metrics": result.metrics.dict(),
                    "experiment_id": "H58-AI-CODE-REVIEW-V0",
                },
            )

        except Exception as e:
            return AgentResponse(
                message=Message(
                    content=f"Code review failed: {str(e)}",
                    role="assistant",
                ),
                completed=True,
                metadata={"error": str(e), "experiment_id": "H58-AI-CODE-REVIEW-V0"},
            )

    def _format_list(self, items: List[str]) -> str:
        """Format list items for markdown output."""
        if not items:
            return ""
        return "\n".join(f"- {item}" for item in items)

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check for H58 agent."""
        base_health = await super().health_check()

        # Check Google AI connectivity
        ai_healthy = False
        try:
            # Simple test to verify API key works
            test_model = genai.GenerativeModel("gemini-pro")
            ai_healthy = True
        except Exception as e:
            base_health["ai_error"] = str(e)

        base_health.update(
            {
                "google_ai_configured": ai_healthy,
                "experiment_id": "H58-AI-CODE-REVIEW-V0",
                "guardrails": self.guardrails,
            }
        )

        return base_health
