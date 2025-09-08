#!/usr/bin/env python3
"""
SOLID-Compliant Content Analysis Service
Single responsibility: Analyze content to determine organization strategy
"""

import logging
import math
from typing import Dict, List, Optional

from interfaces import ContentAnalysis, ContentAnalysisService, ContentTypeStrategy

from services.content_strategies import (
    CulturalContentStrategy,
    GeneralContentStrategy,
    ResearchContentStrategy,
    TechnicalContentStrategy,
)

logger = logging.getLogger(__name__)


class ContentAnalyzer(ContentAnalysisService):
    """
    Analyzes content to determine organization strategy.

    Single Responsibility: Content analysis only
    Open/Closed: Extensible via strategy pattern
    Dependency Inversion: Depends on ContentTypeStrategy abstraction
    """

    def __init__(self, strategies: Optional[List[ContentTypeStrategy]] = None):
        """
        Initialize with content type strategies.

        Args:
            strategies: List of content type strategies to use.
                       If None, uses default strategies.
        """
        if strategies is None:
            self._strategies = [
                CulturalContentStrategy(),
                TechnicalContentStrategy(),
                ResearchContentStrategy(),
                GeneralContentStrategy(),
            ]
        else:
            self._strategies = strategies

        # Build strategy lookup for performance
        self._strategy_map: Dict[str, ContentTypeStrategy] = {
            strategy.get_content_type(): strategy for strategy in self._strategies
        }

        logger.info(
            f"ContentAnalyzer initialized with {len(self._strategies)} strategies"
        )

    async def analyze_content(self, content: str, title: str = "") -> ContentAnalysis:
        """
        Analyze content to determine organization strategy.

        Args:
            content: The content to analyze
            title: Optional title for additional context

        Returns:
            ContentAnalysis with organization recommendations

        Raises:
            ValueError: If content is empty or invalid
        """
        if not content.strip():
            raise ValueError("Content cannot be empty")

        logger.info(f"Analyzing content: {len(content)} characters, title: '{title}'")

        # Basic metrics calculation
        words = content.split()
        word_count = len(words)
        reading_time = max(1, math.ceil(word_count / 200))  # 200 words per minute

        # Determine content type using strategy pattern
        content_type, strategy = self._determine_content_type(content, title)

        # Calculate complexity using appropriate strategy
        complexity_score = strategy.calculate_complexity_score(content, title)

        # Extract key topics using strategy
        key_topics = strategy.extract_key_topics(content, title)

        # Get summary prompt type from strategy
        summary_prompt_type = strategy.get_summary_prompt_type()

        # Decision logic: subpage if >1500 words or high complexity cultural content
        requires_subpage = self._should_create_subpage(
            word_count, content_type, complexity_score
        )

        analysis = ContentAnalysis(
            word_count=word_count,
            reading_time_minutes=reading_time,
            content_type=content_type,
            complexity_score=complexity_score,
            requires_subpage=requires_subpage,
            key_topics=key_topics,
            summary_prompt_type=summary_prompt_type,
        )

        logger.info(
            f"Analysis complete: {content_type} content, "
            f"{word_count} words, subpage: {requires_subpage}"
        )

        return analysis

    def _determine_content_type(
        self, content: str, title: str
    ) -> tuple[str, ContentTypeStrategy]:
        """
        Determine content type using strategy pattern.

        Args:
            content: Content to analyze
            title: Title for additional context

        Returns:
            Tuple of (content_type, strategy_instance)
        """
        content_lower = content.lower()
        title_lower = title.lower()

        strategy_scores = {}

        # Score each strategy
        for strategy in self._strategies:
            score = self._calculate_strategy_score(strategy, content_lower, title_lower)
            strategy_scores[strategy] = score

        # Select strategy with highest score
        best_strategy = max(strategy_scores.keys(), key=lambda s: strategy_scores[s])
        best_score = strategy_scores[best_strategy]

        # Use general strategy if no clear winner (score threshold)
        if best_score < 3 and best_strategy.get_content_type() != "general":
            general_strategy = self._strategy_map.get("general")
            if general_strategy:
                best_strategy = general_strategy

        return best_strategy.get_content_type(), best_strategy

    def _calculate_strategy_score(
        self, strategy: ContentTypeStrategy, content_lower: str, title_lower: str
    ) -> float:
        """
        Calculate how well a strategy matches the content.

        Args:
            strategy: Strategy to evaluate
            content_lower: Lowercase content
            title_lower: Lowercase title

        Returns:
            Score indicating strategy match quality
        """
        # Use keyword-based scoring for content type detection
        content_type = strategy.get_content_type()

        if content_type == "cultural":
            keywords = [
                "lullaby",
                "vietnamese",
                "traditional",
                "cultural",
                "folklore",
                "heritage",
            ]
            return sum(
                3
                for keyword in keywords
                if keyword in content_lower or keyword in title_lower
            )

        elif content_type == "technical":
            keywords = [
                "analysis",
                "methodology",
                "algorithm",
                "system",
                "implementation",
                "process",
            ]
            return sum(
                2
                for keyword in keywords
                if keyword in content_lower or keyword in title_lower
            )

        elif content_type == "research":
            keywords = [
                "research",
                "study",
                "investigation",
                "findings",
                "results",
                "data",
            ]
            return sum(
                2
                for keyword in keywords
                if keyword in content_lower or keyword in title_lower
            )

        else:  # general
            return 1  # Base score for general content

    def _should_create_subpage(
        self, word_count: int, content_type: str, complexity_score: float
    ) -> bool:
        """
        Determine if content should be organized as a subpage.

        Args:
            word_count: Number of words in content
            content_type: Type of content (cultural, technical, etc.)
            complexity_score: Complexity score from strategy

        Returns:
            True if subpage should be created, False for toggle only
        """
        # Base rule: >1500 words gets subpage
        if word_count > 1500:
            return True

        # Special rule: High complexity cultural content gets subpage
        if content_type == "cultural" and complexity_score > 0.6:
            return True

        # Special rule: Very complex technical content gets subpage
        if content_type == "technical" and complexity_score > 0.8:
            return True

        # Default: toggle only
        return False

    def add_strategy(self, strategy: ContentTypeStrategy) -> None:
        """
        Add a new content type strategy (Open/Closed Principle).

        Args:
            strategy: New strategy to add
        """
        self._strategies.append(strategy)
        self._strategy_map[strategy.get_content_type()] = strategy
        logger.info(f"Added new strategy: {strategy.get_content_type()}")

    def get_supported_types(self) -> List[str]:
        """
        Get list of supported content types.

        Returns:
            List of supported content type names
        """
        return list(self._strategy_map.keys())
