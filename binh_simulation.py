import random
import json
from itertools import combinations
import copy
from tqdm import tqdm

# --- Card and Deck Logic ---
SUITS = ['Hearts', 'Diamonds', 'Clubs', 'Spades']
RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
RANK_VALUE = {rank: i for i, rank in enumerate(RANKS)}
HAND_RANKS = {
    'straight_flush': 8, 'four_of_a_kind': 7, 'full_house': 6, 'flush': 5,
    'straight': 4, 'three_of_a_kind': 3, 'two_pair': 2, 'pair': 1, 'high_card': 0
}

def create_deck():
    return [(rank, suit) for suit in SUITS for rank in RANKS]

def deal_hands(deck):
    shuffled_deck = random.sample(deck, len(deck))
    return [shuffled_deck[i:i+13] for i in range(0, 26, 13)] # Only 2 players for this simulation

# --- Hand Evaluation Logic ---
def get_hand_value(hand):
    if not hand: return (-1, [])
    if len(hand) == 3:
        ranks = sorted([RANK_VALUE[r] for r, s in hand], reverse=True)
        is_three_of_a_kind = len(set(r[0] for r in hand)) == 1
        is_pair = len(set(r[0] for r in hand)) == 2
        if is_three_of_a_kind:
            return (HAND_RANKS['three_of_a_kind'], ranks)
        if is_pair:
            pair_rank_val = [r for r in ranks if ranks.count(r) == 2][0]
            other_rank_val = [r for r in ranks if ranks.count(r) == 1][0]
            return (HAND_RANKS['pair'], [pair_rank_val, other_rank_val])
        return (HAND_RANKS['high_card'], ranks)

    if len(hand) == 5:
        ranks = sorted([RANK_VALUE[r] for r, s in hand], reverse=True)
        suits = [s for r, s in hand]
        is_flush = len(set(suits)) == 1
        rank_counts = {r: ranks.count(r) for r in set(ranks)}

        is_straight = False
        unique_ranks = sorted(list(set(ranks)))
        if len(unique_ranks) == 5 and (unique_ranks[4] - unique_ranks[0] == 4):
            is_straight = True
        # Ace-low special case
        elif set(unique_ranks) == {0, 1, 2, 3, 12}:
            is_straight = True
            ranks = [3, 2, 1, 0, -1] # Treat Ace as low for comparison

        is_straight_flush = is_straight and is_flush
        is_four_of_a_kind = 4 in rank_counts.values()
        is_full_house = 3 in rank_counts.values() and 2 in rank_counts.values()
        is_three_of_a_kind = 3 in rank_counts.values()
        is_two_pair = list(rank_counts.values()).count(2) == 2
        is_pair = 2 in rank_counts.values()

        if is_straight_flush: return (HAND_RANKS['straight_flush'], ranks)
        if is_four_of_a_kind:
            four_rank = [r for r, c in rank_counts.items() if c == 4][0]
            kicker = [r for r, c in rank_counts.items() if c == 1][0]
            return (HAND_RANKS['four_of_a_kind'], [four_rank, kicker])
        if is_full_house:
            three_rank = [r for r, c in rank_counts.items() if c == 3][0]
            pair_rank = [r for r, c in rank_counts.items() if c == 2][0]
            return (HAND_RANKS['full_house'], [three_rank, pair_rank])
        if is_flush: return (HAND_RANKS['flush'], ranks)
        if is_straight: return (HAND_RANKS['straight'], ranks)
        if is_three_of_a_kind:
            three_rank = [r for r, c in rank_counts.items() if c == 3][0]
            kickers = sorted([r for r in ranks if r != three_rank], reverse=True)
            return (HAND_RANKS['three_of_a_kind'], [three_rank] + kickers)
        if is_two_pair:
            pair_ranks = sorted([r for r,c in rank_counts.items() if c==2], reverse=True)
            kicker = [r for r,c in rank_counts.items() if c==1][0]
            return (HAND_RANKS['two_pair'], pair_ranks + [kicker])
        if is_pair:
            pair_rank = [r for r, c in rank_counts.items() if c == 2][0]
            kickers = sorted([r for r in ranks if r != pair_rank], reverse=True)
            return (HAND_RANKS['pair'], [pair_rank] + kickers)
        return (HAND_RANKS['high_card'], ranks)
    return (-1, [])

def compare_hands(hand1, hand2):
    value1 = get_hand_value(hand1)
    value2 = get_hand_value(hand2)
    if value1[0] > value2[0]: return 1
    if value1[0] < value2[0]: return -1
    for r1, r2 in zip(value1[1], value2[1]):
        if r1 > r2: return 1
        if r1 < r2: return -1
    return 0

def is_valid_arrangement(front, middle, back):
    return compare_hands(back, middle) >= 0 and compare_hands(middle, front) >= 0

# --- Player Strategies ---
def random_strategy(player_hand):

    attempts = 0
    while attempts < 100: # Try to find a valid arrangement randomly
        shuffled_hand = random.sample(player_hand, len(player_hand))
        front = shuffled_hand[:3]
        middle = shuffled_hand[3:8]
        back = shuffled_hand[8:13]
        if is_valid_arrangement(front, middle, back):
            return front, middle, back
        attempts += 1
    # Fallback to a simple sort if no valid random arrangement found
    sorted_hand = sorted(player_hand, key=lambda x: RANK_VALUE[x[0]])
    return sorted_hand[:3], sorted_hand[3:8], sorted_hand[8:13]


def optimized_strategy(player_hand):

    all_5_card_combos = list(combinations(player_hand, 5))
    all_5_card_combos.sort(key=get_hand_value, reverse=True)

    for back_cand in all_5_card_combos:
        remaining_cards = [c for c in player_hand if c not in back_cand]
        middle_cand_combos = list(combinations(remaining_cards, 5))
        middle_cand_combos.sort(key=get_hand_value, reverse=True)

        for middle_cand in middle_cand_combos:
            front_cand = [c for c in remaining_cards if c not in middle_cand]
            if is_valid_arrangement(front_cand, list(middle_cand), list(back_cand)):
                return front_cand, list(middle_cand), list(back_cand)

    return random_strategy(player_hand) # Fallback

# --- Simulation Logic ---
def run_simulation(num_games):
    optimized_wins = 0
    deck = create_deck()

    for _ in tqdm(range(num_games)):
        player_hands = deal_hands(deck)

        # Player 1: Optimized, Player 2: Random
        p1_arrangement = optimized_strategy(player_hands[0])
        p2_arrangement = random_strategy(player_hands[1])

        p1_score = 0
        p1_score += compare_hands(p1_arrangement[0], p2_arrangement[0])
        p1_score += compare_hands(p1_arrangement[1], p2_arrangement[1])
        p1_score += compare_hands(p1_arrangement[2], p2_arrangement[2])

        if p1_score > 0:
            optimized_wins += 1

    return optimized_wins / num_games if num_games > 0 else 0

def main():
    """
    This script validates Gate 2.0 of the Binh Xap Xam card game simulation.
    It compares the win rate of a random baseline strategy against an optimized one
    over at least 1000 games.
    """
    num_games = 1000
    print(f"Running Binh Xap Xam simulation for {num_games} games...")
    win_rate = run_simulation(num_games)
    print(f"Optimized strategy win rate: {win_rate:.2%}")

    result = {
        "gate_name": "Gate 2.0 Arrangement Optimization",
        "metric": "win_rate_improvement",
        "baseline_strategy": "random",
        "optimized_strategy": "greedy_best_hand_search",
        "num_games": num_games,
        "optimized_win_rate": win_rate,
        "win_rate_improvement": win_rate - 0.5, # Assuming 50% baseline for random
        "passed": win_rate - 0.5 >= 0.15
    }

    with open("binh0-results-gate2.json", "w") as f:
        json.dump(result, f, indent=4)

    print("Results saved to binh0-results-gate2.json")


if __name__ == "__main__":
    main()
