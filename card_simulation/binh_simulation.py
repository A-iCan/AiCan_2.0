import random
from collections import namedtuple

# Card representation
Suit = ['Hearts', 'Diamonds', 'Clubs', 'Spades']
Rank = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
Card = namedtuple('Card', ['rank', 'suit'])

import json

# --- Hand Evaluation Logic ---
def get_rank_value(rank):
    """Converts card rank to a numerical value for sorting."""
    return Rank.index(rank)

def get_hand_value(hand):
    """Calculates the value of a 3 or 5 card poker hand."""
    if not hand:
        return (0, [])

    ranks = sorted([get_rank_value(c.rank) for c in hand], reverse=True)
    suits = {c.suit for c in hand}

    is_flush = len(suits) == 1
    # Note: Ace-low straights are not standard in Binh, so we only check for high straights.
    is_straight = (len(set(ranks)) == len(ranks)) and (ranks[0] - ranks[-1] == len(ranks) - 1)

    # Hand ranking
    if is_straight and is_flush:
        return (8, ranks)  # Straight Flush

    rank_counts = {r: ranks.count(r) for r in set(ranks)}
    counts = sorted(rank_counts.values(), reverse=True)

    if counts[0] == 4:
        return (7, [r for r, c in rank_counts.items() if c == 4], [r for r, c in rank_counts.items() if c == 1]) # Four of a Kind
    if counts == [3, 2]:
        return (6, [r for r, c in rank_counts.items() if c == 3], [r for r, c in rank_counts.items() if c == 2]) # Full House
    if is_flush:
        return (5, ranks) # Flush
    if is_straight:
        return (4, ranks) # Straight
    if counts[0] == 3:
        return (3, [r for r, c in rank_counts.items() if c == 3], sorted([r for r, c in rank_counts.items() if c != 3], reverse=True)) # Three of a Kind
    if counts == [2, 2, 1]:
        pairs = sorted([r for r, c in rank_counts.items() if c == 2], reverse=True)
        return (2, pairs, [r for r, c in rank_counts.items() if c == 1]) # Two Pair
    if counts[0] == 2:
        return (1, [r for r, c in rank_counts.items() if c == 2], sorted([r for r, c in rank_counts.items() if c != 2], reverse=True)) # One Pair
    return (0, ranks) # High Card

# --- Binh Simulation Core Logic ---
class BinhSimulation:
    def __init__(self, num_players=4):
        self.num_players = num_players
        self.deck = [Card(r, s) for r in Rank for s in Suit]
        self.hands = [[] for _ in range(num_players)]
        self.deal()

    def deal(self):
        random.shuffle(self.deck)
        for i in range(13):
            for j in range(self.num_players):
                self.hands[j].append(self.deck.pop(0))

    def get_player_hand(self, player_index):
        if 0 <= player_index < self.num_players:
            return self.hands[player_index]
        return None

    def swap_cards(self, p1_idx, c1_idx, p2_idx, c2_idx):
        if not (0 <= p1_idx < self.num_players and 0 <= p2_idx < self.num_players):
            raise IndexError("Invalid player index.")
        if not (0 <= c1_idx < len(self.hands[p1_idx]) and 0 <= c2_idx < len(self.hands[p2_idx])):
            raise IndexError("Invalid card index.")

        card1 = self.hands[p1_idx][c1_idx]
        card2 = self.hands[p2_idx][c2_idx]
        self.hands[p1_idx][c1_idx] = card2
        self.hands[p2_idx][c2_idx] = card1

    @staticmethod
    def arrange_hand(hand):
        """
        Arranges a 13-card hand into three sub-hands (back, middle, front)
        using a simple sorting-based strategy.
        """
        sorted_hand = sorted(hand, key=lambda c: get_rank_value(c.rank), reverse=True)
        back = sorted_hand[:5]
        middle = sorted_hand[5:10]
        front = sorted_hand[10:]
        return back, middle, front

    @staticmethod
    def compare_players(player1_arranged, player2_arranged):
        """
        Compares two players' arranged hands and returns the net score for player 1.
        """
        score = 0
        if get_hand_value(player1_arranged[0]) > get_hand_value(player2_arranged[0]):
            score += 1
        else:
            score -= 1

        if get_hand_value(player1_arranged[1]) > get_hand_value(player2_arranged[1]):
            score += 1
        else:
            score -= 1

        if get_hand_value(player1_arranged[2]) > get_hand_value(player2_arranged[2]):
            score += 1
        else:
            score -= 1

        return score

# --- Sensitivity Analysis ---
def run_analysis(num_simulations=1000):
    results = {"baseline_win_rate": 0, "swap_win_rate": 0}

    # --- Baseline Simulation ---
    baseline_wins = 0
    for _ in range(num_simulations):
        sim = BinhSimulation()
        all_arranged_hands = [BinhSimulation.arrange_hand(h) for h in sim.hands]

        player0_total_score = 0
        for i in range(1, sim.num_players):
            player0_total_score += BinhSimulation.compare_players(all_arranged_hands[0], all_arranged_hands[i])

        if player0_total_score > 0:
            baseline_wins += 1
    results["baseline_win_rate"] = baseline_wins / num_simulations

    # --- Swap Simulation ---
    swap_wins = 0
    for _ in range(num_simulations):
        sim = BinhSimulation()

        # Simple swap: player 0's worst card with player 1's best card
        p0_hand = sim.get_player_hand(0)
        p1_hand = sim.get_player_hand(1)

        p0_worst_idx = min(range(len(p0_hand)), key=lambda i: get_rank_value(p0_hand[i].rank))
        p1_best_idx = max(range(len(p1_hand)), key=lambda i: get_rank_value(p1_hand[i].rank))

        sim.swap_cards(0, p0_worst_idx, 1, p1_best_idx)

        all_arranged_hands = [BinhSimulation.arrange_hand(h) for h in sim.hands]

        player0_total_score = 0
        for i in range(1, sim.num_players):
            player0_total_score += BinhSimulation.compare_players(all_arranged_hands[0], all_arranged_hands[i])

        if player0_total_score > 0:
            swap_wins += 1
    results["swap_win_rate"] = swap_wins / num_simulations

    return results

if __name__ == '__main__':
    analysis_results = run_analysis()
    with open('binh0-results-sensitivity-analysis.json', 'w') as f:
        json.dump(analysis_results, f, indent=2)
    print("Sensitivity analysis complete. Results saved to binh0-results-sensitivity-analysis.json")
