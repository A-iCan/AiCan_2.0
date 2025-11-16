"""
BlackJack v2: Hypothesis-Driven Blackjack Strategy Optimization Engine

A complete blackjack simulation and hypothesis testing framework for validating
strategy improvements through rigorous statistical analysis.

Framework: AiCan Dev Scientific Method (H/E/M/G)
Authority: SOP v24.1
Version: 2.0.0-beta
"""

__version__ = "2.0.0-beta"
__author__ = "AiCan Team"

from blackjack.core.game_engine import (
    Card,
    Hand,
    Deck,
    Suit,
    Rank,
    BasicStrategy,
    BlackjackGame,
)
from blackjack.strategy.hypothesis_executor import (
    BlackjackHypothesisExecutor,
    BlackjackMetrics,
)
from blackjack.strategy.enhanced_hypothesis_executor import (
    EnhancedHypothesisExecutor,
    HypothesisExecution,
)

__all__ = [
    "Card",
    "Hand",
    "Deck",
    "Suit",
    "Rank",
    "BasicStrategy",
    "BlackjackGame",
    "BlackjackHypothesisExecutor",
    "BlackjackMetrics",
    "EnhancedHypothesisExecutor",
    "HypothesisExecution",
]
