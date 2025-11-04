
import random
import json
from itertools import combinations

# Card ranks and suits
RANKS = '23456789TJQKA'
SUITS = 'cdhs'

class Card:
    def __init__(self, rank, suit):
        self.rank = rank
        self.suit = suit

    def __repr__(self):
        return f"{self.rank}{self.suit}"

    def __lt__(self, other):
        return (RANKS.index(self.rank), self.suit) < (RANKS.index(other.rank), other.suit)

def get_deck():
    return [Card(rank, suit) for rank in RANKS for suit in SUITS]

def evaluate_hand(hand):
    """Evaluates a 3 or 5 card hand and returns a score."""
    if not hand: return (0, [])

    ranks = sorted([RANKS.index(c.rank) for c in hand], reverse=True)

    if len(hand) == 3:
        is_three_of_a_kind = len(set(ranks)) == 1
        is_pair = len(set(ranks)) == 2
        if is_three_of_a_kind: return (3, ranks)
        if is_pair: return (1, ranks)
        return (0, ranks)
    else: # 5-card hand
        suits = [c.suit for c in hand]
        is_flush = len(set(suits)) == 1
        is_straight = all(ranks[i] == ranks[i+1] + 1 for i in range(len(ranks) - 1))

        # Ace-low straight
        if ranks == [RANKS.index('A'), RANKS.index('5'), RANKS.index('4'), RANKS.index('3'), RANKS.index('2')]:
            is_straight = True
            ranks = [RANKS.index('5'), RANKS.index('4'), RANKS.index('3'), RANKS.index('2'), RANKS.index('A')]


        rank_counts = {r: ranks.count(r) for r in set(ranks)}
        is_four_of_a_kind = 4 in rank_counts.values()
        is_full_house = 3 in rank_counts.values() and 2 in rank_counts.values()
        is_three_of_a_kind = 3 in rank_counts.values()
        is_two_pair = list(rank_counts.values()).count(2) == 2
        is_pair = 2 in rank_counts.values()

        if is_straight and is_flush: return (8, ranks)
        if is_four_of_a_kind: return (7, ranks)
        if is_full_house: return (6, ranks)
        if is_flush: return (5, ranks)
        if is_straight: return (4, ranks)
        if is_three_of_a_kind: return (3, ranks)
        if is_two_pair: return (2, ranks)
        if is_pair: return (1, ranks)
        return (0, ranks)

def is_valid_arrangement(hands):
    """Checks if the arrangement of hands is valid."""
    if not hands or any(not h for h in hands): return False
    back_hand, middle_hand, front_hand = hands
    return evaluate_hand(back_hand) >= evaluate_hand(middle_hand) and \
           evaluate_hand(middle_hand) >= evaluate_hand(front_hand)

def arrange_hands_greedy(cards):
    """A greedy approach to arrange hands."""
    sorted_cards = sorted(cards, reverse=True)

    # Generate all 5-card combinations for the back hand
    best_arrangement = None
    best_score = -1

    for back_combo in combinations(sorted_cards, 5):
        remaining_after_back = [c for c in sorted_cards if c not in back_combo]
        for middle_combo in combinations(remaining_after_back, 5):
            front_hand = [c for c in remaining_after_back if c not in middle_combo]

            arrangement = (list(back_combo), list(middle_combo), front_hand)
            if is_valid_arrangement(arrangement):
                score = evaluate_hand(arrangement[0])[0] + evaluate_hand(arrangement[1])[0] + evaluate_hand(arrangement[2])[0]
                if score > best_score:
                    best_score = score
                    best_arrangement = arrangement
    return best_arrangement


def compare_hands(player1_hands, player2_hands):
    """Compares hands and returns the winner."""
    player1_score = 0
    player2_score = 0

    for i in range(3):
        if evaluate_hand(player1_hands[i]) > evaluate_hand(player2_hands[i]):
            player1_score += 1
        else:
            player2_score += 1

    return 1 if player1_score > player2_score else 2

def run_sensitivity_analysis(num_games):
    """Runs a sensitivity analysis simulation."""
    baseline_wins = 0
    swap_front_middle_wins = 0
    swap_middle_back_wins = 0

    valid_games = 0

    for _ in range(num_games):
        deck = get_deck()
        random.shuffle(deck)

        player1_cards = deck[:13]
        player2_cards = deck[13:26]

        player1_base_hands = arrange_hands_greedy(player1_cards)
        player2_hands = arrange_hands_greedy(player2_cards)

        if not player1_base_hands or not player2_hands:
            continue

        valid_games += 1

        # 1. Baseline
        winner = compare_hands(player1_base_hands, player2_hands)
        if winner == 1:
            baseline_wins += 1

        # 2. Swap Front/Middle Sensitivity
        front, middle, back = list(player1_base_hands[2]), list(player1_base_hands[1]), list(player1_base_hands[0])
        if front and middle:
            best_front = max(front)
            worst_middle = min(middle)

            front.remove(best_front)
            middle.remove(worst_middle)
            front.append(worst_middle)
            middle.append(best_front)

            swapped_arrangement = (back, middle, front)
            if is_valid_arrangement(swapped_arrangement):
                winner = compare_hands(swapped_arrangement, player2_hands)
                if winner == 1:
                    swap_front_middle_wins += 1

        # 3. Swap Middle/Back Sensitivity
        front, middle, back = list(player1_base_hands[2]), list(player1_base_hands[1]), list(player1_base_hands[0])
        if middle and back:
            best_middle = max(middle)
            worst_back = min(back)

            middle.remove(best_middle)
            back.remove(worst_back)
            middle.append(worst_back)
            back.append(best_middle)

            swapped_arrangement_2 = (back, middle, front)
            if is_valid_arrangement(swapped_arrangement_2):
                winner = compare_hands(swapped_arrangement_2, player2_hands)
                if winner == 1:
                    swap_middle_back_wins += 1

    return {
        "total_valid_games": valid_games,
        "baseline_win_rate": baseline_wins / valid_games if valid_games > 0 else 0,
        "swap_front_middle_win_rate": swap_front_middle_wins / valid_games if valid_games > 0 else 0,
        "swap_middle_back_win_rate": swap_middle_back_wins / valid_games if valid_games > 0 else 0,
    }

if __name__ == '__main__':
    # Using a smaller number of games to avoid timeout
    analysis_results = run_sensitivity_analysis(num_games=10)
    with open('binh0-results-sensitivity-analysis.json', 'w') as f:
        json.dump(analysis_results, f, indent=2)
    print("Sensitivity analysis complete. Results saved to binh0-results-sensitivity-analysis.json")
