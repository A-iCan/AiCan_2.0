"""Blackjack game engine.

Implements the core blackjack game logic and rules.
"""

from enum import Enum
from dataclasses import dataclass
from typing import List, Optional


class CardSuit(Enum):
    """Card suit."""
    HEARTS = "hearts"
    DIAMONDS = "diamonds"
    CLUBS = "clubs"
    SPADES = "spades"


class CardRank(Enum):
    """Card rank."""
    ACE = "ace"
    TWO = "2"
    THREE = "3"
    FOUR = "4"
    FIVE = "5"
    SIX = "6"
    SEVEN = "7"
    EIGHT = "8"
    NINE = "9"
    TEN = "10"
    JACK = "jack"
    QUEEN = "queen"
    KING = "king"


@dataclass
class Card:
    """Represents a card."""
    suit: CardSuit
    rank: CardRank

    def value(self) -> int:
        """Get card value for blackjack."""
        if self.rank == CardRank.ACE:
            return 11
        elif self.rank in [CardRank.JACK, CardRank.QUEEN, CardRank.KING]:
            return 10
        else:
            return int(self.rank.value)


class GameState(Enum):
    """Game state."""
    SETUP = "setup"
    PLAYING = "playing"
    DEALER_TURN = "dealer_turn"
    FINISHED = "finished"


@dataclass
class Hand:
    """Represents a player hand."""
    cards: List[Card]

    def value(self) -> int:
        """Calculate hand value."""
        total = sum(card.value() for card in self.cards)
        # Adjust for aces
        aces = sum(1 for card in self.cards if card.rank == CardRank.ACE)
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        return total

    def is_blackjack(self) -> bool:
        """Check if hand is blackjack."""
        return len(self.cards) == 2 and self.value() == 21

    def is_bust(self) -> bool:
        """Check if hand is bust."""
        return self.value() > 21


class GameEngine:
    """Blackjack game engine."""

    def __init__(self):
        """Initialize game engine."""
        self.state = GameState.SETUP
        self.player_hand: Optional[Hand] = None
        self.dealer_hand: Optional[Hand] = None

    def start_game(self, player_cards: List[Card], dealer_cards: List[Card]):
        """Start a new game.

        Args:
            player_cards: Initial player cards
            dealer_cards: Initial dealer cards
        """
        self.player_hand = Hand(player_cards)
        self.dealer_hand = Hand(dealer_cards)
        self.state = GameState.PLAYING

    def hit(self, card: Card) -> bool:
        """Player hits (takes a card).

        Args:
            card: Card to add

        Returns:
            True if move was valid, False if bust
        """
        if self.player_hand is None:
            return False
        self.player_hand.cards.append(card)
        return not self.player_hand.is_bust()

    def stand(self):
        """Player stands (ends turn)."""
        self.state = GameState.DEALER_TURN

    def get_result(self) -> Optional[str]:
        """Get game result.

        Returns:
            "win", "loss", "push", or None if game not finished
        """
        if self.state != GameState.FINISHED:
            return None

        player_value = self.player_hand.value()
        dealer_value = self.dealer_hand.value()

        if player_value > 21:
            return "loss"
        elif dealer_value > 21:
            return "win"
        elif player_value > dealer_value:
            return "win"
        elif player_value < dealer_value:
            return "loss"
        else:
            return "push"
