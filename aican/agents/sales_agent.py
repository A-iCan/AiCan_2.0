#!/usr/bin/env python3
"""
Sales Agent - Lead Scoring and Segmentation

Minimal viable implementation for monetization workflows.
Scores leads and assigns segments based on product fit and engagement potential.
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType


class LeadSegment(Enum):
    """Lead segmentation categories"""

    FOUNDER = "founder"  # Solo founders, early-stage startups
    DEVELOPER = "developer"  # Individual developers
    AGENCY = "agency"  # Development agencies
    ENTERPRISE = "enterprise"  # Large organizations
    UNQUALIFIED = "unqualified"  # Low fit or engagement


class LeadSource(Enum):
    """Lead source tracking"""

    GUMROAD = "gumroad"
    FORM = "form"
    TWITTER = "twitter"
    GITHUB = "github"
    REFERRAL = "referral"
    ORGANIC = "organic"
    UNKNOWN = "unknown"


@dataclass
class LeadScore:
    """Lead scoring result"""

    total_score: float  # 0-100
    segment: LeadSegment
    fit_score: float  # Product fit (0-50)
    engagement_score: float  # Engagement potential (0-50)
    reasoning: str
    confidence: float  # 0-1
    recommended_action: str


class SalesAgent(BaseSpecializedAgent):
    """
    Sales Agent for lead qualification and prioritization.

    Implements simple but effective lead scoring based on:
    - Product fit signals (tech stack, use case)
    - Engagement signals (source, behavior, responsiveness)
    """

    def __init__(self, agent_id: str = "sales_agent", llm_model=None):
        """
        Initialize Sales Agent.

        Args:
            agent_id: Unique identifier for the agent
            llm_model: Language model for agent operations (optional)
        """
        super().__init__(agent_id, llm_model)
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Sales Agent {agent_id} initialized")

    def _define_capabilities(self) -> Dict[str, float]:
        """Define Sales Agent capabilities."""
        return {
            "lead_scoring": 0.88,
            "segmentation": 0.85,
            "product_matching": 0.82,
            "prioritization": 0.87,
        }

    def score_lead(
        self, lead_record: Dict[str, Any], context: Optional[Dict[str, Any]] = None
    ) -> LeadScore:
        """
        Score a lead and assign segment.

        Args:
            lead_record: Lead data (must include 'email', optional: 'name', 'source', etc.)
            context: Additional context for scoring

        Returns:
            LeadScore with total score, segment, and recommendations
        """
        context = context or {}

        # Extract lead attributes
        email = lead_record.get("email", "")
        name = lead_record.get("name", "")
        source = lead_record.get("source", LeadSource.UNKNOWN.value)
        company = lead_record.get("company", "")
        role = lead_record.get("role", "")
        use_case = lead_record.get("use_case", "")

        # Calculate fit score (0-50)
        fit_score = self._calculate_fit_score(
            email=email,
            company=company,
            role=role,
            use_case=use_case,
        )

        # Calculate engagement score (0-50)
        engagement_score = self._calculate_engagement_score(
            source=source,
            has_company=bool(company),
            has_use_case=bool(use_case),
        )

        # Total score
        total_score = fit_score + engagement_score

        # Determine segment
        segment = self._assign_segment(
            total_score=total_score,
            role=role,
            company=company,
            use_case=use_case,
        )

        # Generate reasoning
        reasoning = self._generate_reasoning(
            total_score=total_score,
            fit_score=fit_score,
            engagement_score=engagement_score,
            segment=segment,
            source=source,
        )

        # Recommend action
        recommended_action = self._recommend_action(total_score, segment)

        # Calculate confidence
        confidence = self._calculate_confidence(lead_record)

        return LeadScore(
            total_score=total_score,
            segment=segment,
            fit_score=fit_score,
            engagement_score=engagement_score,
            reasoning=reasoning,
            confidence=confidence,
            recommended_action=recommended_action,
        )

    def _calculate_fit_score(
        self,
        email: str,
        company: str,
        role: str,
        use_case: str,
    ) -> float:
        """Calculate product fit score (0-50)."""
        score = 0.0

        # Email domain signals (max 15 points)
        if email:
            domain = email.split("@")[-1].lower()
            if domain in ["gmail.com", "yahoo.com", "hotmail.com"]:
                score += 5  # Personal email (likely solo founder/developer)
            elif company and domain.endswith(".com"):
                score += 15  # Company email (higher intent)
            else:
                score += 8  # Other email

        # Role signals (max 15 points)
        role_lower = role.lower()
        if any(
            keyword in role_lower
            for keyword in ["founder", "ceo", "cto", "owner", "co-founder"]
        ):
            score += 15  # Decision maker
        elif any(
            keyword in role_lower
            for keyword in ["developer", "engineer", "architect", "tech lead"]
        ):
            score += 12  # Technical user
        elif any(keyword in role_lower for keyword in ["manager", "director", "vp"]):
            score += 10  # Influencer
        else:
            score += 5  # Other

        # Use case clarity (max 20 points)
        if use_case:
            use_case_lower = use_case.lower()
            # High-value use cases
            if any(
                keyword in use_case_lower
                for keyword in [
                    "automation",
                    "agent",
                    "workflow",
                    "integration",
                    "ai",
                    "sales",
                    "customer",
                ]
            ):
                score += 20
            else:
                score += 10
        else:
            score += 0  # No use case provided

        return min(score, 50.0)  # Cap at 50

    def _calculate_engagement_score(
        self,
        source: str,
        has_company: bool,
        has_use_case: bool,
    ) -> float:
        """Calculate engagement potential score (0-50)."""
        score = 0.0

        # Source quality (max 25 points)
        source_scores = {
            LeadSource.GUMROAD.value: 25,  # Already purchased
            LeadSource.REFERRAL.value: 20,  # High trust
            LeadSource.GITHUB.value: 18,  # Technical + intentional
            LeadSource.FORM.value: 15,  # Direct inquiry
            LeadSource.TWITTER.value: 12,  # Social signal
            LeadSource.ORGANIC.value: 10,  # Discovery
            LeadSource.UNKNOWN.value: 5,  # Unknown
        }
        score += source_scores.get(source, 5)

        # Data completeness (max 25 points)
        if has_company:
            score += 15
        if has_use_case:
            score += 10

        return min(score, 50.0)  # Cap at 50

    def _assign_segment(
        self,
        total_score: float,
        role: str,
        company: str,
        use_case: str,
    ) -> LeadSegment:
        """Assign lead segment based on score and attributes."""
        role_lower = role.lower()

        # Enterprise signals
        if company and any(
            keyword in role_lower
            for keyword in ["director", "vp", "head of", "manager"]
        ):
            return LeadSegment.ENTERPRISE

        # Agency signals
        if company and any(
            keyword in use_case.lower()
            for keyword in ["client", "agency", "consulting"]
        ):
            return LeadSegment.AGENCY

        # Founder signals
        if any(
            keyword in role_lower for keyword in ["founder", "ceo", "cto", "owner"]
        ):
            return LeadSegment.FOUNDER

        # Developer signals
        if any(
            keyword in role_lower
            for keyword in ["developer", "engineer", "architect"]
        ):
            return LeadSegment.DEVELOPER

        # Score-based fallback
        if total_score >= 60:
            return LeadSegment.FOUNDER  # High-value individual
        elif total_score >= 40:
            return LeadSegment.DEVELOPER
        else:
            return LeadSegment.UNQUALIFIED

    def _generate_reasoning(
        self,
        total_score: float,
        fit_score: float,
        engagement_score: float,
        segment: LeadSegment,
        source: str,
    ) -> str:
        """Generate human-readable reasoning for score."""
        return (
            f"Total Score: {total_score:.1f}/100 "
            f"(Fit: {fit_score:.1f}/50, Engagement: {engagement_score:.1f}/50). "
            f"Segment: {segment.value}. "
            f"Source: {source}. "
        )

    def _recommend_action(self, total_score: float, segment: LeadSegment) -> str:
        """Recommend next action based on score and segment."""
        if segment == LeadSegment.UNQUALIFIED:
            return "nurture_low_priority"

        if total_score >= 70:
            return "contact_immediately"
        elif total_score >= 50:
            return "contact_within_24h"
        elif total_score >= 30:
            return "add_to_campaign"
        else:
            return "nurture_low_priority"

    def _calculate_confidence(self, lead_record: Dict[str, Any]) -> float:
        """Calculate confidence in scoring (0-1)."""
        # More data = higher confidence
        data_points = sum(
            [
                bool(lead_record.get("email")),
                bool(lead_record.get("name")),
                bool(lead_record.get("company")),
                bool(lead_record.get("role")),
                bool(lead_record.get("use_case")),
                bool(lead_record.get("source")),
            ]
        )
        return min(data_points / 6.0, 1.0)

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute sales agent functionality (required by BaseSpecializedAgent)."""
        # Extract lead data from state
        lead_record = state.context.get("lead_record", {}) if hasattr(state, 'context') else {}

        # Score lead
        score_result = self.score_lead(lead_record, context=state.context if hasattr(state, 'context') else {})

        # Return execution result
        return {
            "success": True,
            "lead_score": score_result.total_score,
            "lead_segment": score_result.segment.value,
            "recommended_action": score_result.recommended_action,
            "fit_score": score_result.fit_score,
            "engagement_score": score_result.engagement_score,
            "confidence": score_result.confidence,
            "reasoning": score_result.reasoning,
        }
        """
        Execute Sales Agent workflow (required by BaseSpecializedAgent).

        Args:
            state: Current agent state with lead data

        Returns:
            Dictionary with execution results
        """
        # Extract lead data from state (state is a dict)
        context = state.get("context", {})
        lead_record = context.get("lead_record", {})
        Execute sales agent workflow (required by BaseSpecializedAgent).

        Args:
            state: Current agent state with lead data in context

        Returns:
            Dict containing execution result, score, and metadata
        """
        try:
            # Extract lead data from state
            lead_record = state.context.get("lead_record", {})

            if not lead_record:
                return {
                    "success": False,
                    "error": "No lead_record found in state.context",
                    "lead_score": None,
                }

            # Score the lead
            score_result = self.score_lead(lead_record, context=state.context)

            # Update state with results
            updated_state = await self._aprocess_impl(state)

            # Return execution result
            return {
                "success": True,
                "lead_score": {
                    "total_score": score_result.total_score,
                    "segment": score_result.segment.value,
                    "fit_score": score_result.fit_score,
                    "engagement_score": score_result.engagement_score,
                    "confidence": score_result.confidence,
                    "recommended_action": score_result.recommended_action,
                    "reasoning": score_result.reasoning,
                },
                "state": updated_state,
            }
        except Exception as e:
            self.logger.error(f"Sales agent execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "lead_score": None,
            }

    async def _aprocess_impl(self, state: AiCanAgentState) -> AiCanAgentState:
        """Process state asynchronously (required by BaseSpecializedAgent)."""
        # Extract lead data from state
        lead_record = state.context.get("lead_record", {})

        # Score lead
        score_result = self.score_lead(lead_record, context=context)

        # Update state
        context["lead_score"] = score_result.total_score
        context["lead_segment"] = score_result.segment.value
        context["recommended_action"] = score_result.recommended_action
        state["context"] = context

        # Add artifact
        artifacts = state.get("artifacts", [])
        artifacts.append(
            Artifact(
                artifact_id=f"sales_score_{datetime.now().isoformat()}",
                artifact_type=ArtifactType.REPORT,
                content=score_result.reasoning,
                metadata={
                    "total_score": score_result.total_score,
                    "fit_score": score_result.fit_score,
                    "engagement_score": score_result.engagement_score,
                    "segment": score_result.segment.value,
                    "confidence": score_result.confidence,
                    "recommended_action": score_result.recommended_action,
                },
            )
        )
        state["artifacts"] = artifacts

        # Return execution result
        return {
            "success": True,
            "lead_score": score_result.total_score,
            "segment": score_result.segment.value,
            "recommended_action": score_result.recommended_action,
            "confidence": score_result.confidence,
        }

    async def _aprocess_impl(self, state: AiCanAgentState) -> AiCanAgentState:
        """Process state asynchronously (legacy method for compatibility)."""
        await self.execute(state)
        return state
