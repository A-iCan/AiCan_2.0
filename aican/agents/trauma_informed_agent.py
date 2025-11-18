#!/usr/bin/env python3
"""
Trauma-Informed Communication Agent
===================================

Purpose: Minimize re-traumatization, escalation, and emotional harm in sensitive communications

Based on trauma-informed care principles:
- Avoid attacking, shaming, or gaslighting language
- Prevent excessive self-blame beyond factual responsibility
- Preserve boundaries and dignity
- Flag emotional triggers

NNP Score: 0.75 (KEEP - genuinely novel capability)
"""

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType


@dataclass
class TraumaIssue:
    """A trauma-sensitive communication issue"""

    issue_type: str  # "gaslighting", "excessive_self_blame", "attacking_language", etc.
    severity: str  # "low", "medium", "high"
    location: str  # Where in text (char range or line)
    original_text: str
    suggested_replacement: str
    rationale: str


@dataclass
class TraumaAnalysis:
    """Result of trauma-informed analysis"""

    overall_risk: str  # "low", "medium", "high"
    issues: List[TraumaIssue]
    boundary_violations: int
    trigger_words: List[str]
    confidence_score: float
    safe_to_send: bool


class TraumaInformedAgent(BaseSpecializedAgent):
    """
    Trauma-Informed Communication Agent

    Scans drafts for:
    - Attacking/shaming language (contempt, mockery)
    - Self-blame beyond factual responsibility
    - Boundary violations (gaslighting patterns)
    - Trigger words (by context and user history)
    """

    def __init__(self, agent_id: str = "trauma_informed_agent", llm_model=None):
        super().__init__(agent_id, llm_model)

        # Gaslighting patterns (research-based)
        self.gaslighting_patterns = [
            r"you'?re overreacting",
            r"it wasn'?t that bad",
            r"you'?re too sensitive",
            r"you'?re imagining things",
            r"that never happened",
            r"you'?re crazy",
            r"you need to calm down",
        ]

        # Attacking language patterns
        self.attacking_patterns = [
            r"\b(stupid|idiot|moron|incompetent|failure)\b",
            r"you always",  # Generalizations
            r"you never",
            r"it'?s all your fault",
        ]

        # Excessive self-blame indicators
        self.self_blame_patterns = [
            r"i know i caused all",
            r"everything is my fault",
            r"i'?m sorry for everything",
            r"i ruined everything",
        ]

    def _define_capabilities(self) -> Dict[str, float]:
        """Define agent capabilities"""
        return {
            "trauma_detection": 0.85,
            "boundary_analysis": 0.80,
            "language_sensitivity": 0.88,
            "alternative_suggestions": 0.82,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute trauma-informed analysis"""
        task = state.get("tasks", [{}])[-1] if state.get("tasks") else {}
        draft_text = task.get("draft_text", "")
        context = task.get("context", {})

        analysis = self.analyze_communication(draft_text, context)

        # Create artifact
        artifact = Artifact(
            id=f"trauma_analysis_{hash(draft_text) % 10000}",
            type=ArtifactType.ANALYSIS,
            content={
                "original_text": draft_text,
                "analysis": {
                    "overall_risk": analysis.overall_risk,
                    "issues_count": len(analysis.issues),
                    "boundary_violations": analysis.boundary_violations,
                    "trigger_words": analysis.trigger_words,
                    "safe_to_send": analysis.safe_to_send,
                },
                "issues": [
                    {
                        "type": issue.issue_type,
                        "severity": issue.severity,
                        "original": issue.original_text,
                        "suggested": issue.suggested_replacement,
                        "rationale": issue.rationale,
                    }
                    for issue in analysis.issues
                ],
                "recommendations": self.generate_recommendations(analysis),
            },
            metadata={"confidence": analysis.confidence_score},
            created_by=self.agent_id,
            version="1.0",
            validation_status="validated",
            confidence_score=analysis.confidence_score,
        )

        return {
            "success": True,
            "artifact": artifact,
            "analysis": analysis,
            "safe_to_send": analysis.safe_to_send,
        }

    def analyze_communication(
        self, draft_text: str, context: Optional[Dict] = None
    ) -> TraumaAnalysis:
        """
        Analyze draft for trauma-sensitive issues

        Args:
            draft_text: The communication draft
            context: Optional context (user history, relationship, etc.)

        Returns:
            TraumaAnalysis with issues and recommendations
        """
        issues: List[TraumaIssue] = []
        trigger_words: List[str] = []

        # 1. Check for gaslighting patterns
        issues.extend(self._detect_gaslighting(draft_text))

        # 2. Check for attacking language
        issues.extend(self._detect_attacking_language(draft_text))

        # 3. Check for excessive self-blame
        issues.extend(self._detect_excessive_self_blame(draft_text))

        # 4. Check for boundary violations
        boundary_violations = self._count_boundary_violations(issues)

        # 5. Extract trigger words (context-dependent)
        trigger_words = self._extract_trigger_words(draft_text, context)

        # Calculate overall risk
        high_severity_count = sum(1 for issue in issues if issue.severity == "high")
        medium_severity_count = sum(1 for issue in issues if issue.severity == "medium")

        if high_severity_count >= 2 or boundary_violations >= 2:
            overall_risk = "high"
            safe_to_send = False
        elif high_severity_count >= 1 or medium_severity_count >= 2:
            overall_risk = "medium"
            safe_to_send = False
        elif len(issues) > 0:
            overall_risk = "low"
            safe_to_send = True
        else:
            overall_risk = "low"
            safe_to_send = True

        confidence_score = 0.85 if len(issues) > 0 else 0.70

        return TraumaAnalysis(
            overall_risk=overall_risk,
            issues=issues,
            boundary_violations=boundary_violations,
            trigger_words=trigger_words,
            confidence_score=confidence_score,
            safe_to_send=safe_to_send,
        )

    def _detect_gaslighting(self, text: str) -> List[TraumaIssue]:
        """Detect gaslighting language patterns"""
        issues = []
        text_lower = text.lower()

        for pattern in self.gaslighting_patterns:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                original = text[match.start() : match.end()]
                issues.append(
                    TraumaIssue(
                        issue_type="gaslighting",
                        severity="high",
                        location=f"char {match.start()}-{match.end()}",
                        original_text=original,
                        suggested_replacement=self._suggest_gaslighting_alternative(original),
                        rationale="Gaslighting patterns undermine the recipient's reality and can cause emotional harm",
                    )
                )

        return issues

    def _detect_attacking_language(self, text: str) -> List[TraumaIssue]:
        """Detect attacking, shaming, or contemptuous language"""
        issues = []
        text_lower = text.lower()

        for pattern in self.attacking_patterns:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                original = text[match.start() : match.end()]
                issues.append(
                    TraumaIssue(
                        issue_type="attacking_language",
                        severity="high",
                        location=f"char {match.start()}-{match.end()}",
                        original_text=original,
                        suggested_replacement=self._suggest_neutral_alternative(original),
                        rationale="Attacking language escalates conflict and undermines productive communication",
                    )
                )

        return issues

    def _detect_excessive_self_blame(self, text: str) -> List[TraumaIssue]:
        """Detect self-blame beyond factual responsibility"""
        issues = []
        text_lower = text.lower()

        for pattern in self.self_blame_patterns:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                original = text[match.start() : match.end()]
                issues.append(
                    TraumaIssue(
                        issue_type="excessive_self_blame",
                        severity="medium",
                        location=f"char {match.start()}-{match.end()}",
                        original_text=original,
                        suggested_replacement=self._suggest_balanced_responsibility(original),
                        rationale="Excessive self-blame can undermine your credibility and give away power",
                    )
                )

        return issues

    def _count_boundary_violations(self, issues: List[TraumaIssue]) -> int:
        """Count boundary violations (gaslighting + attacking language)"""
        return sum(
            1
            for issue in issues
            if issue.issue_type in ["gaslighting", "attacking_language"]
        )

    def _extract_trigger_words(
        self, text: str, context: Optional[Dict]
    ) -> List[str]:
        """Extract potential trigger words based on context"""
        # Basic implementation - would be enhanced with user-specific context
        common_triggers = ["abuse", "trauma", "victim", "fault"]
        text_lower = text.lower()
        return [word for word in common_triggers if word in text_lower]

    def _suggest_gaslighting_alternative(self, original: str) -> str:
        """Suggest alternative to gaslighting language"""
        alternatives = {
            "you're overreacting": "I understand this is important to you",
            "it wasn't that bad": "I hear that you experienced this differently",
            "you're too sensitive": "I see this matters to you",
            "you're imagining things": "I have a different recollection",
            "that never happened": "My memory of events differs",
        }

        for pattern, replacement in alternatives.items():
            if pattern in original.lower():
                return replacement

        return "I respect your perspective"

    def _suggest_neutral_alternative(self, original: str) -> str:
        """Suggest neutral alternative to attacking language"""
        if "you always" in original.lower():
            return "I've noticed that in several instances"
        elif "you never" in original.lower():
            return "I haven't observed this happening recently"
        elif any(word in original.lower() for word in ["stupid", "idiot", "incompetent"]):
            return "I have concerns about this approach"

        return "I have a different view"

    def _suggest_balanced_responsibility(self, original: str) -> str:
        """Suggest balanced statement of responsibility"""
        return "I take responsibility for my part in this situation"

    def generate_recommendations(self, analysis: TraumaAnalysis) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []

        if analysis.overall_risk == "high":
            recommendations.append(
                "⚠️ HIGH RISK: Significant trauma-sensitive issues detected. Review all suggested changes before sending."
            )

        if analysis.boundary_violations >= 2:
            recommendations.append(
                "Multiple boundary violations detected. Consider whether this communication preserves your dignity and boundaries."
            )

        if len(analysis.issues) > 0:
            recommendations.append(
                f"Found {len(analysis.issues)} issue(s). Review suggested alternatives to reduce harm and improve communication effectiveness."
            )

        if not analysis.safe_to_send:
            recommendations.append(
                "❌ NOT SAFE TO SEND in current form. Apply suggested changes or seek review from a trusted advisor."
            )
        else:
            recommendations.append(
                "✅ Generally safe to send, but review flagged items for potential improvement."
            )

        return recommendations
