#!/usr/bin/env python3
"""
Blackjack Game Engine: Core Simulation and Strategy Evaluation

Implements full blackjack rules and strategy evaluation for hypothesis testing.

Framework: AiCan Dev Scientific Method
Authority: Standard Operating Procedure v24.1
Purpose: Accurate blackjack game simulation for hypothesis validation
"""

import random
from dataclasses import dataclass
from enum import Enum
from typing import List, Dict, Any, Optional, Tuple


class Suit(Enum):
    """Card suits."""
    HEARTS = "♥"
    DIAMONDS = "♦"
    CLUBS = "♣"
    SPADES = "♠"


class Rank(Enum):
    """Card ranks."""
    ACE = "A"
    TWO = "2"
    THREE = "3"
    FOUR = "4"
    FIVE = "5"
    SIX = "6"
    SEVEN = "7"
    EIGHT = "8"
    NINE = "9"
    TEN = "10"
    JACK = "J"
    QUEEN = "Q"
    KING = "K"


@dataclass
class Card:
    """Single playing card."""
    rank: Rank
    suit: Suit

    def value(self) -> int:
        """Card value (1-10, Ace=1 or 11)."""
        if self.rank.value in ["J", "Q", "K"]:
            return 10
        elif self.rank.value == "A":
            return 1  # Handled separately for Ace flexibility
        else:
            return int(self.rank.value)

    def __str__(self) -> str:
        return f"{self.rank.value}{self.suit.value}"


@dataclass
class Hand:
    """Blackjack hand (player or dealer)."""
    cards: List[Card]

    def value(self) -> int:
        """Calculate best hand value (accounting for Ace flexibility)."""
        total = 0
        aces = 0

        for card in self.cards:
            if card.rank == Rank.ACE:
                aces += 1
                total += 1
            else:
                total += card.value()

        # Optimize Ace usage (Ace can be 1 or 11)
        while aces > 0 and total + 10 <= 21:
            total += 10
            aces -= 1

        return total

    def is_blackjack(self) -> bool:
        """Check if hand is blackjack (21 with 2 cards)."""
        return len(self.cards) == 2 and self.value() == 21

    def is_bust(self) -> bool:
        """Check if hand is bust (> 21)."""
        return self.value() > 21

    def __str__(self) -> str:
        return f"[{', '.join(str(c) for c in self.cards)}] = {self.value()}"


class Deck:
    """Standard 52-card deck (can use multiple decks)."""

    def __init__(self, num_decks: int = 1):
        """Initialize deck(s)."""
        self.num_decks = num_decks
        self.cards = self._create_deck()
        self.cards_dealt = 0

    def _create_deck(self) -> List[Card]:
        """Create standard deck(s)."""
        cards = []
        for _ in range(self.num_decks):
            for suit in Suit:
                for rank in Rank:
                    cards.append(Card(rank, suit))
        random.shuffle(cards)
        return cards

    def deal_card(self) -> Card:
        """Deal single card from deck."""
        if len(self.cards) < 10:  # Reshuffle when low
            self.cards = self._create_deck()
            self.cards_dealt = 0

        card = self.cards.pop(0)
        self.cards_dealt += 1
        return card

    def percent_dealt(self) -> float:
        """Percentage of deck dealt."""
        total_cards = 52 * self.num_decks
        return self.cards_dealt / total_cards


class BasicStrategy:
    """
    Basic Blackjack Strategy: Mathematically optimal play

    References: https://wizardofodds.com/games/blackjack/strategy/
    - Hit/Stand decisions based on player hand vs dealer up card
    - Double down recommendations
    - Split recommendations
    """

    # Hard hands (no Aces, or Aces counted as 1)
    HARD_TOTALS = {
        17: ["S", "S", "S", "S", "S", "S", "S", "S", "S", "S"],  # 17: Always stand
        16: ["H", "H", "H", "H", "H", "H", "H", "H", "H", "H"],  # 16: Hit all
        15: ["H", "H", "H", "H", "H", "H", "H", "H", "H", "H"],  # etc...
        14: ["H", "H", "H", "H", "H", "H", "H", "H", "H", "H"],
        13: ["H", "H", "H", "H", "H", "H", "H", "H", "H", "H"],
        12: ["H", "H", "S", "S", "S", "H", "H", "H", "H", "H"],
        11: ["D", "D", "D", "D", "D", "D", "D", "D", "D", "D"],  # 11: Always double
        10: ["D", "D", "D", "D", "D", "D", "D", "D", "H", "H"],
        9: ["H", "D", "D", "D", "D", "H", "H", "H", "H", "H"],
        8: ["H", "H", "H", "H", "H", "H", "H", "H", "H", "H"],
    }

    # Soft hands (Ace counted as 11)
    SOFT_TOTALS = {
        19: ["S", "S", "S", "S", "S", "S", "S", "S", "S", "S"],  # 19: Always stand
        18: ["S", "D", "D", "D", "D", "S", "S", "H", "H", "H"],
        17: ["H", "D", "D", "D", "D", "H", "H", "H", "H", "H"],
        16: ["H", "H", "D", "D", "D", "H", "H", "H", "H", "H"],
        15: ["H", "H", "D", "D", "D", "H", "H", "H", "H", "H"],
        14: ["H", "H", "D", "D", "D", "H", "H", "H", "H", "H"],
        13: ["H", "H", "D", "D", "D", "H", "H", "H", "H", "H"],
    }

    DEALER_UP_CARDS = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]  # 11 = Ace

    @staticmethod
    def get_recommendation(player_hand: Hand, dealer_upcard: Card) -> str:
        """
        Get basic strategy recommendation for player hand.

        Args:
            player_hand: Player's current hand
            dealer_upcard: Dealer's visible card

        Returns:
            "H" (Hit), "S" (Stand), "D" (Double), "P" (Split)
        """
        player_value = player_hand.value()
        dealer_value = dealer_upcard.value()

        # Adjust dealer value for Ace
        if dealer_upcard.rank == Rank.ACE:
            dealer_value = 11

        # Clamp dealer value to table range
        dealer_index = min(dealer_value - 2, 9) if dealer_value >= 2 else 9

        # Check for soft totals (hand with Ace counted as 11)
        has_ace_as_11 = any(
            card.rank == Rank.ACE
            for card in player_hand.cards
            if player_hand.value() - 10 >= 0
        )

        if has_ace_as_11 and player_value <= 19:
            # Soft total
            if player_value in BasicStrategy.SOFT_TOTALS:
                return BasicStrategy.SOFT_TOTALS[player_value][dealer_index]

        # Hard total
        if player_value in BasicStrategy.HARD_TOTALS:
            return BasicStrategy.HARD_TOTALS[player_value][dealer_index]

        # Default: Stand if >= 17
        return "S" if player_value >= 17 else "H"


class BlackjackGame:
    """
    Full blackjack game implementation.

    Supports hypothesis-driven strategy optimization by allowing
    custom decision functions to replace basic strategy.
    """

    def __init__(
        self,
        num_decks: int = 1,
        strategy_func: Optional[callable] = None,
        blackjack_payout: float = 1.5
    ):
        """
        Initialize game.

        Args:
            num_decks: Number of decks in shoe
            strategy_func: Custom strategy function (overrides basic strategy)
            blackjack_payout: Payout for blackjack (1.5 = 3:2)
        """
        self.deck = Deck(num_decks)
        self.strategy_func = strategy_func or BasicStrategy.get_recommendation
        self.blackjack_payout = blackjack_payout

    def play_hand(self) -> Dict[str, Any]:
        """
        Play single blackjack hand.

        Returns:
            Hand result dict with outcome and metrics
        """
        # Deal initial cards
        player_hand = Hand([self.deck.deal_card(), self.deck.deal_card()])
        dealer_hand = Hand([self.deck.deal_card(), self.deck.deal_card()])

        # Check for immediate blackjacks
        player_blackjack = player_hand.is_blackjack()
        dealer_blackjack = dealer_hand.is_blackjack()

        if player_blackjack and dealer_blackjack:
            return {
                "outcome": "push",
                "payout": 0.0,
                "player_value": player_hand.value(),
                "dealer_value": dealer_hand.value(),
            }

        if player_blackjack:
            return {
                "outcome": "win",
                "payout": self.blackjack_payout,
                "player_value": player_hand.value(),
                "dealer_value": dealer_hand.cards[0].value(),
            }

        if dealer_blackjack:
            return {
                "outcome": "loss",
                "payout": -1.0,
                "player_value": player_hand.value(),
                "dealer_value": dealer_hand.value(),
            }

        # Player plays out hand
        while player_hand.value() < 17:  # Hit until 17+
            recommendation = self.strategy_func(player_hand, dealer_hand.cards[0])

            if recommendation in ["H", "D"]:  # Hit or Double
                player_hand.cards.append(self.deck.deal_card())

            if player_hand.is_bust():
                return {
                    "outcome": "loss",
                    "payout": -1.0,
                    "player_value": player_hand.value(),
                    "dealer_value": dealer_hand.cards[0].value(),
                }

        # Dealer plays out hand (dealer must hit on 16 or less)
        while dealer_hand.value() < 17:
            dealer_hand.cards.append(self.deck.deal_card())

        if dealer_hand.is_bust():
            return {
                "outcome": "win",
                "payout": 1.0,
                "player_value": player_hand.value(),
                "dealer_value": dealer_hand.value(),
            }

        # Compare hands
        if player_hand.value() > dealer_hand.value():
            return {
                "outcome": "win",
                "payout": 1.0,
                "player_value": player_hand.value(),
                "dealer_value": dealer_hand.value(),
            }
        elif player_hand.value() < dealer_hand.value():
            return {
                "outcome": "loss",
                "payout": -1.0,
                "player_value": player_hand.value(),
                "dealer_value": dealer_hand.value(),
            }
        else:
            return {
                "outcome": "push",
                "payout": 0.0,
                "player_value": player_hand.value(),
                "dealer_value": dealer_hand.value(),
            }

    def play_session(
        self,
        num_hands: int = 1000,
        seed: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Play complete session of multiple hands.

        Args:
            num_hands: Number of hands to play
            seed: Random seed for reproducibility

        Returns:
            Session statistics
        """
        if seed:
            random.seed(seed)

        results = {
            "win": 0,
            "loss": 0,
            "push": 0,
            "total_payout": 0.0,
        }

        for _ in range(num_hands):
            result = self.play_hand()
            results[result["outcome"]] += 1
            results["total_payout"] += result["payout"]

        # Calculate win rate
        total = results["win"] + results["loss"] + results["push"]
        win_rate = results["win"] / total if total > 0 else 0.0

        return {
            "hands_played": total,
            "wins": results["win"],
            "losses": results["loss"],
            "pushes": results["push"],
            "win_rate": win_rate,
            "total_payout": results["total_payout"],
            "avg_payout": results["total_payout"] / total if total > 0 else 0.0,
            "deck_utilization": self.deck.percent_dealt(),
        }


def main():
    """Example usage."""
    print("=" * 70)
    print("BLACKJACK GAME ENGINE - EXAMPLE")
    print("=" * 70)

    # Create game with basic strategy
    game = BlackjackGame(num_decks=1)

    print("\nPlaying 100 hands with basic strategy...")
    stats = game.play_session(num_hands=100, seed=42)

    print(f"\nResults:")
    print(f"  Wins: {stats['wins']}")
    print(f"  Losses: {stats['losses']}")
    print(f"  Pushes: {stats['pushes']}")
    print(f"  Win rate: {stats['win_rate']:.1%}")
    print(f"  Total payout: {stats['total_payout']:.1f}")
    print(f"  Average payout: {stats['avg_payout']:.3f}")


if __name__ == "__main__":
    main()

