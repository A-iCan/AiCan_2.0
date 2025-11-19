#!/usr/bin/env python3
"""
Negotiation Strategy Agent
==========================

Purpose: Optimize long-term outcomes using behavioral economics and negotiation theory

Based on:
- BATNA (Best Alternative To Negotiated Agreement)
- Anchoring and framing effects
- Loss aversion and prospect theory
- Sequential concessions
- Weak framing detection

NNP Score: 0.72 (KEEP - genuinely novel capability)
"""

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from aican.agents.specialized import BaseSpecializedAgent
from aican.state.models import AiCanAgentState, Artifact, ArtifactType


@dataclass
class WeakPhrase:
    """A weak framing phrase that undermines negotiating position"""

    phrase: str
    location: str
    weakness_type: str  # "hedging", "apologetic", "uncertain", "diminishing"
    suggested_replacement: str
    rationale: str


@dataclass
class BATNAAnalysis:
    """Best Alternative To Negotiated Agreement analysis"""

    current_ask: Optional[float]  # What you're asking for
    min_acceptable: Optional[float]  # Your walk-away point
    cost_of_alternative: Optional[float]  # Cost of your best alternative
    recommendation: str
    confidence: float


@dataclass
class AnchoringStrategy:
    """Anchoring strategy for initial offers"""

    first_offer: float
    rationale: str
    aspiration_point: float  # Your ideal outcome
    reservation_point: float  # Your minimum
    expected_settlement: float
    confidence: float


@dataclass
class NegotiationAnalysis:
    """Complete negotiation analysis"""

    weak_phrases: List[WeakPhrase]
    batna: Optional[BATNAAnalysis]
    anchoring: Optional[AnchoringStrategy]
    framing_score: float  # 0-1, higher is better
    power_position: str  # "weak", "balanced", "strong"
    recommendations: List[str]
    confidence_score: float


class NegotiationAgent(BaseSpecializedAgent):
    """
    Negotiation Strategy Agent

    Capabilities:
    - BATNA (Best Alternative) assessment
    - Weak framing detection ("just", "maybe", "I was wondering if")
    - Anchoring strategy suggestions
    - Sequential concession patterns
    """

    def __init__(self, agent_id: str = "negotiation_agent", llm_model=None):
        super().__init__(agent_id, llm_model)

        # Weak framing patterns (research-based)
        self.hedging_words = [
            r"\bjust\b",
            r"\bmaybe\b",
            r"\bperhaps\b",
            r"\bpossibly\b",
            r"\bkinda\b",
            r"\bsorta\b",
        ]

        self.apologetic_patterns = [
            r"i'?m sorry to bother",
            r"sorry for bothering",
            r"hate to bother you",
            r"sorry to ask",
        ]

        self.uncertain_patterns = [
            r"i was wondering if",
            r"would you mind",
            r"if you could possibly",
            r"if it'?s not too much trouble",
        ]

        self.diminishing_patterns = [
            r"it'?s just a small",
            r"it'?s only",
            r"just quickly",
            r"real quick",
        ]

    def _define_capabilities(self) -> Dict[str, float]:
        """Define agent capabilities"""
        return {
            "batna_analysis": 0.85,
            "weak_framing_detection": 0.90,
            "anchoring_strategy": 0.82,
            "power_assessment": 0.80,
        }

    async def execute(self, state: AiCanAgentState) -> Dict[str, Any]:
        """Execute negotiation analysis"""
        task = state.get("tasks", [{}])[-1] if state.get("tasks") else {}
        draft_text = task.get("draft_text", "")
        context = task.get("context", {})

        analysis = self.analyze_negotiation(draft_text, context)

        # Create artifact
        artifact = Artifact(
            id=f"negotiation_analysis_{hash(draft_text) % 10000}",
            type=ArtifactType.ANALYSIS,
            content={
                "original_text": draft_text,
                "analysis": {
                    "weak_phrases_count": len(analysis.weak_phrases),
                    "framing_score": analysis.framing_score,
                    "power_position": analysis.power_position,
                },
                "weak_phrases": [
                    {
                        "phrase": wp.phrase,
                        "type": wp.weakness_type,
                        "suggested": wp.suggested_replacement,
                        "rationale": wp.rationale,
                    }
                    for wp in analysis.weak_phrases
                ],
                "batna": (
                    {
                        "current_ask": analysis.batna.current_ask,
                        "min_acceptable": analysis.batna.min_acceptable,
                        "recommendation": analysis.batna.recommendation,
                    }
                    if analysis.batna
                    else None
                ),
                "anchoring": (
                    {
                        "first_offer": analysis.anchoring.first_offer,
                        "rationale": analysis.anchoring.rationale,
                        "expected_settlement": analysis.anchoring.expected_settlement,
                    }
                    if analysis.anchoring
                    else None
                ),
                "recommendations": analysis.recommendations,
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
            "framing_score": analysis.framing_score,
        }

    def analyze_negotiation(
        self, draft_text: str, context: Optional[Dict] = None
    ) -> NegotiationAnalysis:
        """
        Analyze draft for negotiation effectiveness

        Args:
            draft_text: The communication draft
            context: Optional context (goal, current_offer, alternatives, etc.)

        Returns:
            NegotiationAnalysis with strategic recommendations
        """
        if context is None:
            context = {}

        # 1. Detect weak framing
        weak_phrases = self.detect_weak_framing(draft_text)

        # 2. Assess BATNA (if context provided)
        batna = None
        if "goal" in context or "current_offer" in context:
            batna = self.assess_batna(context)

        # 3. Suggest anchoring (if negotiating numbers)
        anchoring = None
        if "aspiration" in context or "reservation" in context:
            anchoring = self.suggest_anchoring(context)

        # 4. Calculate framing score (0-1)
        framing_score = self._calculate_framing_score(draft_text, weak_phrases)

        # 5. Assess power position
        power_position = self._assess_power_position(framing_score, batna)

        # 6. Generate recommendations
        recommendations = self._generate_recommendations(
            weak_phrases, batna, anchoring, framing_score
        )

        confidence_score = 0.85 if len(weak_phrases) > 0 or batna else 0.70

        return NegotiationAnalysis(
            weak_phrases=weak_phrases,
            batna=batna,
            anchoring=anchoring,
            framing_score=framing_score,
            power_position=power_position,
            recommendations=recommendations,
            confidence_score=confidence_score,
        )

    def detect_weak_framing(self, text: str) -> List[WeakPhrase]:
        """
        Detect weak framing phrases that undermine negotiating position

        Returns:
            List of WeakPhrase objects with suggested replacements
        """
        weak_phrases: List[WeakPhrase] = []
        text_lower = text.lower()

        # 1. Hedging words
        for pattern in self.hedging_words:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                original = text[match.start() : match.end()]
                weak_phrases.append(
                    WeakPhrase(
                        phrase=original,
                        location=f"char {match.start()}-{match.end()}",
                        weakness_type="hedging",
                        suggested_replacement=self._remove_hedging(text, match),
                        rationale="Hedging words weaken your position and signal uncertainty",
                    )
                )

        # 2. Apologetic patterns
        for pattern in self.apologetic_patterns:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                original = text[match.start() : match.end()]
                weak_phrases.append(
                    WeakPhrase(
                        phrase=original,
                        location=f"char {match.start()}-{match.end()}",
                        weakness_type="apologetic",
                        suggested_replacement=self._suggest_assertive_opening(original),
                        rationale="Apologizing for legitimate requests signals low confidence",
                    )
                )

        # 3. Uncertain patterns
        for pattern in self.uncertain_patterns:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                original = text[match.start() : match.end()]
                weak_phrases.append(
                    WeakPhrase(
                        phrase=original,
                        location=f"char {match.start()}-{match.end()}",
                        weakness_type="uncertain",
                        suggested_replacement=self._suggest_direct_ask(original),
                        rationale="Indirect questions dilute your ask and invite refusal",
                    )
                )

        # 4. Diminishing patterns
        for pattern in self.diminishing_patterns:
            matches = re.finditer(pattern, text_lower, re.IGNORECASE)
            for match in matches:
                original = text[match.start() : match.end()]
                weak_phrases.append(
                    WeakPhrase(
                        phrase=original,
                        location=f"char {match.start()}-{match.end()}",
                        weakness_type="diminishing",
                        suggested_replacement=self._suggest_value_framing(original),
                        rationale="Diminishing your request signals it's not important",
                    )
                )

        return weak_phrases

    def assess_batna(self, context: Dict[str, Any]) -> BATNAAnalysis:
        """
        Assess Best Alternative To Negotiated Agreement

        Context should include:
        - goal: What you're trying to achieve
        - current_offer: What's on the table (optional)
        - cost_of_alternative: Cost of your best alternative
        - min_acceptable: Your walk-away point (optional)

        Returns:
            BATNAAnalysis with strategic recommendation
        """
        current_ask = context.get("current_offer")
        min_acceptable = context.get("min_acceptable")
        cost_of_alternative = context.get("cost_of_alternative")

        # Calculate recommendation
        if cost_of_alternative is not None and min_acceptable is not None:
            if current_ask and current_ask < min_acceptable:
                recommendation = (
                    f"Current ask (${current_ask}) is below your minimum acceptable "
                    f"(${min_acceptable}). Consider walking away or increasing your ask."
                )
            elif current_ask and current_ask < cost_of_alternative:
                recommendation = (
                    f"Current ask (${current_ask}) is below cost of alternative "
                    f"(${cost_of_alternative}). You're leaving value on the table."
                )
            else:
                recommendation = "Current ask aligns with your BATNA. Proceed with confidence."
        else:
            recommendation = "Define your walk-away point and cost of alternatives before negotiating."

        confidence = 0.85 if all([current_ask, min_acceptable, cost_of_alternative]) else 0.60

        return BATNAAnalysis(
            current_ask=current_ask,
            min_acceptable=min_acceptable,
            cost_of_alternative=cost_of_alternative,
            recommendation=recommendation,
            confidence=confidence,
        )

    def suggest_anchoring(self, context: Dict[str, Any]) -> AnchoringStrategy:
        """
        Suggest anchoring strategy for initial offer

        Context should include:
        - aspiration: Your ideal outcome
        - reservation: Your minimum acceptable
        - market_rate: Industry standard (optional)

        Returns:
            AnchoringStrategy with first offer recommendation
        """
        aspiration = context.get("aspiration", 0)
        reservation = context.get("reservation", 0)
        market_rate = context.get("market_rate")

        # Strategy: Anchor higher than aspiration (leaves room for concessions)
        first_offer = aspiration * 1.15 if aspiration > 0 else 0

        # Expected settlement (behavioral economics: midpoint bias)
        expected_settlement = (first_offer + reservation) / 2

        if market_rate:
            rationale = (
                f"First offer: ${first_offer:.0f} (15% above aspiration of ${aspiration:.0f}). "
                f"Market rate: ${market_rate:.0f}. Expected settlement: ${expected_settlement:.0f}. "
                "Anchoring high sets favorable reference point and leaves negotiation room."
            )
        else:
            rationale = (
                f"First offer: ${first_offer:.0f} (15% above aspiration of ${aspiration:.0f}). "
                f"Expected settlement: ${expected_settlement:.0f}. "
                "Anchoring high creates negotiation room while signaling confidence."
            )

        confidence = 0.80 if aspiration > 0 and reservation > 0 else 0.50

        return AnchoringStrategy(
            first_offer=first_offer,
            rationale=rationale,
            aspiration_point=aspiration,
            reservation_point=reservation,
            expected_settlement=expected_settlement,
            confidence=confidence,
        )

    def _calculate_framing_score(
        self, text: str, weak_phrases: List[WeakPhrase]
    ) -> float:
        """
        Calculate framing strength (0-1, higher is better)

        Factors:
        - Fewer weak phrases = higher score
        - Longer text tolerates more weak phrases
        - Hedging/apologetic worse than diminishing
        """
        if not text:
            return 0.5

        word_count = len(text.split())
        weak_count = len(weak_phrases)

        # Weight by weakness type
        weighted_weak_count = sum(
            2.0 if wp.weakness_type in ["hedging", "apologetic"] else 1.0
            for wp in weak_phrases
        )

        # Normalize by text length
        weak_density = weighted_weak_count / max(word_count, 1) * 100  # per 100 words

        # Score: 1.0 (no weak phrases) down to 0.0 (>5% weak density)
        score = max(0.0, 1.0 - (weak_density / 5.0))

        return round(score, 2)

    def _assess_power_position(
        self, framing_score: float, batna: Optional[BATNAAnalysis]
    ) -> str:
        """Assess overall power position in negotiation"""
        if framing_score >= 0.8:
            return "strong"
        elif framing_score >= 0.5:
            return "balanced"
        else:
            return "weak"

    def _generate_recommendations(
        self,
        weak_phrases: List[WeakPhrase],
        batna: Optional[BATNAAnalysis],
        anchoring: Optional[AnchoringStrategy],
        framing_score: float,
    ) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []

        if framing_score < 0.5:
            recommendations.append(
                f"⚠️ WEAK FRAMING (score: {framing_score:.2f}/1.0). Your language signals low confidence. "
                "Remove hedging and apologetic phrases to strengthen your position."
            )

        if len(weak_phrases) >= 5:
            recommendations.append(
                f"Found {len(weak_phrases)} weak phrases. Each one dilutes your ask. "
                "Apply suggested replacements to improve framing."
            )

        if batna:
            recommendations.append(f"BATNA: {batna.recommendation}")

        if anchoring:
            recommendations.append(f"ANCHORING: {anchoring.rationale}")

        if not recommendations:
            recommendations.append(
                f"✅ Strong framing (score: {framing_score:.2f}/1.0). Your language is confident and direct."
            )

        return recommendations

    def _remove_hedging(self, text: str, match: re.Match) -> str:
        """Remove hedging word from context"""
        # Extract surrounding context
        start = max(0, match.start() - 20)
        end = min(len(text), match.end() + 20)
        context = text[start:end]

        # Remove the hedging word
        cleaned = context.replace(match.group(), "").strip()
        return f"[Remove '{match.group()}']: {cleaned}"

    def _suggest_assertive_opening(self, original: str) -> str:
        """Suggest assertive alternative to apologetic opening"""
        if "sorry" in original.lower():
            return "I need to discuss"
        elif "bother" in original.lower():
            return "I'd like to address"
        return "I'm writing to"

    def _suggest_direct_ask(self, original: str) -> str:
        """Suggest direct alternative to uncertain phrasing"""
        if "wondering if" in original.lower():
            return "I'm requesting that you"
        elif "would you mind" in original.lower():
            return "Please"
        elif "if you could possibly" in original.lower():
            return "I need you to"
        return "Please"

    def _suggest_value_framing(self, original: str) -> str:
        """Suggest value-focused alternative to diminishing phrasing"""
        if "just a small" in original.lower():
            return "an important"
        elif "only" in original.lower():
            return "[remove 'only']"
        elif "quick" in original.lower():
            return "focused"
        return "[emphasize value instead]"
