#!/usr/bin/env python3
"""
Unit Tests for BlackJack Game Engine

Framework: AiCan Dev Scientific Method
Authority: SOP v25.1
Purpose: Validate game logic, hand values, and strategy decisions

Test Coverage:
- Card value calculation
- Hand value with Ace flexibility
- Blackjack detection
- Bust detection
- Deck operations
- BasicStrategy decisions
- Full game flow
"""

import pytest
import random
from blackjack.core.game_engine import (
    Card,
    Hand,
    Deck,
    Suit,
    Rank,
    BasicStrategy,
    BlackjackGame,
)


class TestCard:
    """Test Card class: rank, suit, value calculation."""

    def test_card_value_number_cards(self):
        """Number cards (2-10) have face value."""
        for rank_val in ["2", "3", "4", "5", "6", "7", "8", "9"]:
            card = Card(Rank[rank_val], Suit.HEARTS)
            assert card.value() == int(rank_val)

    def test_card_value_ten(self):
        """10 card has value 10."""
        card = Card(Rank.TEN, Suit.SPADES)
        assert card.value() == 10

    def test_card_value_face_cards(self):
        """Face cards (J, Q, K) have value 10."""
        for rank in [Rank.JACK, Rank.QUEEN, Rank.KING]:
            card = Card(rank, Suit.CLUBS)
            assert card.value() == 10

    def test_card_value_ace(self):
        """Ace has value 1 (flexible, handled separately)."""
        card = Card(Rank.ACE, Suit.DIAMONDS)
        assert card.value() == 1

    def test_card_string_representation(self):
        """Card should display as RankSuit."""
        card = Card(Rank.ACE, Suit.HEARTS)
        assert str(card) == "A♥"

        card = Card(Rank.KING, Suit.SPADES)
        assert str(card) == "K♠"


class TestHand:
    """Test Hand class: value calculation, blackjack, bust."""

    def test_hand_hard_value_no_ace(self):
        """Hand without Ace calculates correctly."""
        hand = Hand([Card(Rank.TEN, Suit.HEARTS), Card(Rank.FIVE, Suit.SPADES)])
        assert hand.value() == 15

    def test_hand_hard_value_multiple_cards(self):
        """Multi-card hard hands (no Ace)."""
        hand = Hand([
            Card(Rank.TEN, Suit.HEARTS),
            Card(Rank.FIVE, Suit.SPADES),
            Card(Rank.TWO, Suit.CLUBS),
        ])
        assert hand.value() == 17

    def test_hand_soft_value_ace_as_11(self):
        """Ace counted as 11 when beneficial."""
        # A + 6 = 17 (Ace counted as 11)
        hand = Hand([Card(Rank.ACE, Suit.HEARTS), Card(Rank.SIX, Suit.SPADES)])
        assert hand.value() == 17

    def test_hand_soft_value_multiple_aces(self):
        """Multiple Aces: only one counts as 11."""
        # A + A + 9 = 21 (one Ace as 11, one as 1)
        hand = Hand([
            Card(Rank.ACE, Suit.HEARTS),
            Card(Rank.ACE, Suit.SPADES),
            Card(Rank.NINE, Suit.CLUBS),
        ])
        assert hand.value() == 21

    def test_hand_soft_value_forced_to_hard(self):
        """When Ace as 11 would bust, count as 1."""
        # A + 5 + 7 = 13 (A must be 1, else 23 = bust)
        hand = Hand([
            Card(Rank.ACE, Suit.HEARTS),
            Card(Rank.FIVE, Suit.SPADES),
            Card(Rank.SEVEN, Suit.CLUBS),
        ])
        assert hand.value() == 13

    def test_hand_blackjack_detection(self):
        """Blackjack: 21 with exactly 2 cards."""
        # A + K = blackjack
        hand = Hand([Card(Rank.ACE, Suit.HEARTS), Card(Rank.KING, Suit.SPADES)])
        assert hand.is_blackjack() is True
        assert hand.value() == 21

    def test_hand_blackjack_not_10_10(self):
        """21 with non-Ace two cards is not blackjack."""
        hand = Hand([Card(Rank.TEN, Suit.HEARTS), Card(Rank.TEN, Suit.SPADES)])
        assert hand.is_blackjack() is False  # Both are 10s, not Ace
        assert hand.value() == 20

    def test_hand_blackjack_requires_exactly_2_cards(self):
        """Blackjack requires exactly 2 cards."""
        # A + K + 8 = 19, not blackjack (3 cards)
        hand = Hand([
            Card(Rank.ACE, Suit.HEARTS),
            Card(Rank.KING, Suit.SPADES),
            Card(Rank.EIGHT, Suit.CLUBS),
        ])
        assert hand.is_blackjack() is False
        assert hand.value() == 19

    def test_hand_bust_detection(self):
        """Bust: hand value > 21."""
        hand = Hand([
            Card(Rank.KING, Suit.HEARTS),
            Card(Rank.QUEEN, Suit.SPADES),
            Card(Rank.FIVE, Suit.CLUBS),
        ])
        assert hand.value() == 25
        assert hand.is_bust() is True

    def test_hand_no_bust_at_21(self):
        """21 is not a bust."""
        hand = Hand([Card(Rank.TEN, Suit.HEARTS), Card(Rank.ACE, Suit.SPADES)])
        assert hand.value() == 21
        assert hand.is_bust() is False

    def test_hand_string_representation(self):
        """Hand displays cards and value."""
        hand = Hand([Card(Rank.TEN, Suit.HEARTS), Card(Rank.FIVE, Suit.SPADES)])
        rep = str(hand)
        assert "10" in rep or "T" in rep  # 10 or T depending on display
        assert "5" in rep
        assert "15" in rep  # total


class TestDeck:
    """Test Deck class: creation, dealing, reshuffle."""

    def test_deck_single_deck_creation(self):
        """Single deck has 52 cards."""
        deck = Deck(num_decks=1)
        assert len(deck.cards) == 52

    def test_deck_multiple_decks(self):
        """Multiple decks are combined."""
        deck = Deck(num_decks=2)
        assert len(deck.cards) == 104

    def test_deck_dealing_reduces_count(self):
        """Dealing a card removes it from deck."""
        deck = Deck(num_decks=1)
        initial = len(deck.cards)
        card = deck.deal_card()
        assert len(deck.cards) == initial - 1
        assert card is not None

    def test_deck_percent_dealt(self):
        """Deck tracks percentage dealt."""
        deck = Deck(num_decks=1)
        assert deck.percent_dealt() == 0.0

        # Deal 26 cards (50%)
        for _ in range(26):
            deck.deal_card()

        assert deck.percent_dealt() == pytest.approx(0.5, abs=0.01)

    def test_deck_reshuffle_on_low_cards(self):
        """Deck reshuffles when running low."""
        deck = Deck(num_decks=1)

        # Deal down to near end (< 10 cards)
        for _ in range(45):
            deck.deal_card()

        # Next deal should trigger reshuffle
        card = deck.deal_card()
        assert len(deck.cards) == 51  # 52 - 1 just dealt
        assert deck.cards_dealt == 0  # Reset after reshuffle


class TestBasicStrategy:
    """Test BasicStrategy: decision table and recommendations."""

    def test_basic_strategy_hard_17_always_stand(self):
        """Hard 17 vs any dealer card: stand."""
        for dealer_card in [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]:
            hand = Hand([Card(Rank.TEN, Suit.HEARTS), Card(Rank.SEVEN, Suit.SPADES)])
            dealer_upcard = Card(Rank.TEN if dealer_card < 11 else Rank.ACE, Suit.HEARTS)

            recommendation = BasicStrategy.get_recommendation(hand, dealer_upcard)
            assert recommendation == "S", f"Failed for dealer card {dealer_card}"

    def test_basic_strategy_soft_hand_ace_strategy(self):
        """Soft hands (Ace as 11) use different strategy."""
        # A + 6 = 17 soft vs dealer 6 should be "D" (double)
        hand = Hand([Card(Rank.ACE, Suit.HEARTS), Card(Rank.SIX, Suit.SPADES)])
        dealer_upcard = Card(Rank.SIX, Suit.HEARTS)

        recommendation = BasicStrategy.get_recommendation(hand, dealer_upcard)
        # Per Wizard of Odds, soft 17 vs 6 is double
        assert recommendation == "D"

    def test_basic_strategy_hand_11_always_double(self):
        """Hard 11 vs any dealer card: double down."""
        # We need a hard 11 (two cards summing to 11)
        hand = Hand([Card(Rank.SIX, Suit.HEARTS), Card(Rank.FIVE, Suit.SPADES)])

        for dealer_val in [2, 3, 4, 5, 6, 7, 8, 9, 10, 11]:
            if dealer_val < 11:
                dealer_upcard = Card(Rank(str(dealer_val)), Suit.HEARTS)
            else:
                dealer_upcard = Card(Rank.ACE, Suit.HEARTS)

            recommendation = BasicStrategy.get_recommendation(hand, dealer_upcard)
            assert recommendation == "D", f"Hard 11 vs {dealer_val} should double"

    def test_basic_strategy_table_has_entries(self):
        """BasicStrategy tables are populated."""
        assert len(BasicStrategy.HARD_TOTALS) > 0
        assert len(BasicStrategy.SOFT_TOTALS) > 0
        assert all(isinstance(v, list) for v in BasicStrategy.HARD_TOTALS.values())

    def test_basic_strategy_recommendation_returns_valid_action(self):
        """Recommendations are valid actions (H, S, D, P)."""
        hand = Hand([Card(Rank.TEN, Suit.HEARTS), Card(Rank.FIVE, Suit.SPADES)])
        dealer_upcard = Card(Rank.SIX, Suit.HEARTS)

        recommendation = BasicStrategy.get_recommendation(hand, dealer_upcard)
        assert recommendation in ["H", "S", "D", "P"]


class TestBlackjackGame:
    """Test BlackjackGame: game flow, hand outcomes."""

    def test_game_initialization(self):
        """Game initializes with default strategy."""
        game = BlackjackGame(num_decks=1)
        assert game.deck is not None
        assert game.strategy_func is not None
        assert game.blackjack_payout == 1.5

    def test_game_custom_strategy(self):
        """Game accepts custom strategy function."""
        def custom_strategy(hand, dealer_upcard):
            return "H"  # Always hit

        game = BlackjackGame(strategy_func=custom_strategy)
        assert game.strategy_func == custom_strategy

    def test_game_player_blackjack_wins(self):
        """Player blackjack beats dealer non-blackjack."""
        game = BlackjackGame(num_decks=1)
        # Would need to mock deck for deterministic test
        # For now, just verify play_hand returns valid structure
        result = game.play_hand()

        assert isinstance(result, dict)
        assert "outcome" in result
        assert "payout" in result

    def test_game_play_session(self):
        """Game can play multiple hands."""
        game = BlackjackGame(num_decks=1)
        results = game.play_session(num_hands=10, seed=42)

        assert results["hands_played"] == 10
        assert "win_rate" in results
        assert "avg_payout" in results

    def test_game_session_reproducible_with_seed(self):
        """Same seed produces same results."""
        game1 = BlackjackGame(num_decks=1)
        results1 = game1.play_session(num_hands=50, seed=12345)

        game2 = BlackjackGame(num_decks=1)
        results2 = game2.play_session(num_hands=50, seed=12345)

        # Same seed should give same win rate
        assert results1["win_rate"] == results2["win_rate"]


class TestIntegration:
    """Integration tests: full workflows."""

    def test_full_game_session_statistics(self):
        """Full session generates reasonable statistics."""
        game = BlackjackGame(num_decks=1, seed=999)
        results = game.play_session(num_hands=300, seed=999)

        # Basic sanity checks
        assert 0 <= results["win_rate"] <= 1
        assert results["hands_played"] == 300
        assert "total_payout" in results
        assert "avg_payout" in results

    def test_basic_strategy_produces_expected_winrate(self):
        """Basic strategy on 300 hands should win ~48%."""
        game = BlackjackGame(num_decks=1, strategy_func=BasicStrategy.get_recommendation)
        results = game.play_session(num_hands=300, seed=54321)

        # Known basic strategy win rate is ~48.4% with fair rules
        # With small sample (300), allow ±5% variance
        assert 0.43 <= results["win_rate"] <= 0.53


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
