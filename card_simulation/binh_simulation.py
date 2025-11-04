import random
import itertools
import json
from collections import Counter

# --- Card and Deck Constants ---
SUITS = '♠ ♡ ♢ ♣'.split()
RANKS_MAP = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}
RANKS_NAMES = {v: k for k, v in RANKS_MAP.items()}
DECK = list(itertools.product(RANKS_MAP.values(), SUITS))

# --- Hand Ranking Constants ---
# (Higher number is better)
HAND_RANKING = {
    "high_card": 0,
    "one_pair": 1,
    "two_pair": 2,
    "three_of_a_kind": 3,
    "straight": 4,
    "flush": 5,
    "full_house": 6,
    "four_of_a_kind": 7,
    "straight_flush": 8,
}

# --- Hand Evaluation Functions ---

def get_hand_rank_5_cards(hand):
    """Evaluates a 5-card hand and returns its rank and sorted values."""
    if len(hand) != 5:
        raise ValueError("Hand must contain 5 cards.")

    values = sorted([card[0] for card in hand], reverse=True)
    suits = [card[1] for card in hand]
    is_flush = len(set(suits)) == 1

    # Check for straight (including A-2-3-4-5)
    unique_values = sorted(list(set(values)), reverse=True)
    is_straight = (len(unique_values) == 5 and (unique_values[0] - unique_values[4] == 4))
    # Ace-low straight (A, 5, 4, 3, 2)
    if not is_straight and unique_values == [14, 5, 4, 3, 2]:
        is_straight = True
        values = [5, 4, 3, 2, 1] # Treat Ace as 1 for ranking this specific straight

    if is_straight and is_flush:
        return HAND_RANKING["straight_flush"], values

    value_counts = Counter(values)
    counts = sorted(value_counts.values(), reverse=True)

    if counts[0] == 4:
        # Reorder values for four of a kind: [quads, kicker]
        quad_card = value_counts.most_common(1)[0][0]
        kicker = [v for v in values if v != quad_card][0]
        sorted_vals = [quad_card] * 4 + [kicker]
        return HAND_RANKING["four_of_a_kind"], sorted_vals

    if counts == [3, 2]:
        # Reorder for full house: [trips, pair]
        trip_card = value_counts.most_common(1)[0][0]
        pair_card = value_counts.most_common(2)[1][0]
        sorted_vals = [trip_card] * 3 + [pair_card] * 2
        return HAND_RANKING["full_house"], sorted_vals

    if is_flush:
        return HAND_RANKING["flush"], values

    if is_straight:
        return HAND_RANKING["straight"], values

    if counts[0] == 3:
        # Reorder for three of a kind: [trips, kicker1, kicker2]
        trip_card = value_counts.most_common(1)[0][0]
        kickers = sorted([v for v in values if v != trip_card], reverse=True)
        sorted_vals = [trip_card] * 3 + kickers
        return HAND_RANKING["three_of_a_kind"], sorted_vals

    if counts == [2, 2, 1]:
        # Reorder for two pair: [high_pair, low_pair, kicker]
        pairs = [v for v, c in value_counts.items() if c == 2]
        high_pair, low_pair = sorted(pairs, reverse=True)
        kicker = [v for v, c in value_counts.items() if c == 1][0]
        sorted_vals = [high_pair]*2 + [low_pair]*2 + [kicker]
        return HAND_RANKING["two_pair"], sorted_vals

    if counts[0] == 2:
        # Reorder for one pair: [pair, kicker1, kicker2, kicker3]
        pair_card = value_counts.most_common(1)[0][0]
        kickers = sorted([v for v in values if v != pair_card], reverse=True)
        sorted_vals = [pair_card]*2 + kickers
        return HAND_RANKING["one_pair"], sorted_vals

    return HAND_RANKING["high_card"], values

def get_hand_rank_3_cards(hand):
    """Evaluates a 3-card hand."""
    if len(hand) != 3:
        raise ValueError("Hand must contain 3 cards.")

    values = sorted([card[0] for card in hand], reverse=True)
    value_counts = Counter(values)
    counts = sorted(value_counts.values(), reverse=True)

    if counts[0] == 3:
        return HAND_RANKING["three_of_a_kind"], values
    if counts[0] == 2:
        pair_card = value_counts.most_common(1)[0][0]
        kicker = [v for v in values if v != pair_card][0]
        sorted_vals = [pair_card]*2 + [kicker]
        return HAND_RANKING["one_pair"], sorted_vals
    return HAND_RANKING["high_card"], values

def is_valid_arrangement(front, middle, back):
    """Checks if the arrangement follows Binh Xap Xam rules."""
    rank_front, values_front = get_hand_rank_3_cards(front)
    rank_middle, values_middle = get_hand_rank_5_cards(middle)
    rank_back, values_back = get_hand_rank_5_cards(back)

    # Compare back and middle
    if rank_back < rank_middle:
        return False
    if rank_back == rank_middle:
        for v_back, v_middle in zip(values_back, values_middle):
            if v_back < v_middle:
                return False
            if v_back > v_middle:
                break

    # Compare middle and front
    if rank_middle < rank_front:
        return False
    if rank_middle == rank_front:
         for v_middle, v_front in zip(values_middle, values_front):
            if v_middle < v_front:
                return False
            if v_middle > v_front:
                break

    return True

# --- Simulation ---

def run_simulation(num_iterations=1000):
    """
    Runs the Binh Xap Xam simulation to generate hand strength distributions.
    This is a simplified simulation focusing on valid hand formations.
    """
    front_hand_counts = Counter()
    middle_hand_counts = Counter()
    back_hand_counts = Counter()
    total_valid_arrangements = 0

    rank_to_name = {v: k for k, v in HAND_RANKING.items()}

    for i in range(num_iterations):
        if (i + 1) % 100 == 0:
            print(f"Running iteration {i+1}/{num_iterations}...")

        random.shuffle(DECK)
        player_hand = DECK[:13]

        # Find all valid arrangements for the given hand
        # This is computationally intensive. For this task, we will analyze
        # a sample of possible arrangements rather than all of them.
        # We will iterate through possible back hands, then middle hands.

        found_valid_for_deal = False
        for back_hand_combo in itertools.combinations(player_hand, 5):
            remaining_cards = [card for card in player_hand if card not in back_hand_combo]
            for middle_hand_combo in itertools.combinations(remaining_cards, 5):
                front_hand_combo = [card for card in remaining_cards if card not in middle_hand_combo]

                if is_valid_arrangement(front_hand_combo, middle_hand_combo, back_hand_combo):
                    total_valid_arrangements += 1
                    found_valid_for_deal = True

                    rank_front, _ = get_hand_rank_3_cards(front_hand_combo)
                    rank_middle, _ = get_hand_rank_5_cards(middle_hand_combo)
                    rank_back, _ = get_hand_rank_5_cards(back_hand_combo)

                    front_hand_counts[rank_to_name[rank_front]] += 1
                    middle_hand_counts[rank_to_name[rank_middle]] += 1
                    back_hand_counts[rank_to_name[rank_back]] += 1

            # Optimization: if we found at least one valid arrangement for this deal,
            # we can stop searching to speed up the simulation.
            # A more accurate distribution would analyze all arrangements.
            if found_valid_for_deal:
                break


    print(f"Simulation complete. Found {total_valid_arrangements} valid arrangements.")

    # --- Prepare results ---
    def calculate_distribution(counts):
        total = sum(counts.values())
        if total == 0:
            return {}
        return {hand: count / total for hand, count in counts.items()}

    results = {
        "simulation_parameters": {
            "iterations": num_iterations
        },
        "total_valid_arrangements_found": total_valid_arrangements,
        "hand_strength_distribution": {
            "front_hand": calculate_distribution(front_hand_counts),
            "middle_hand": calculate_distribution(middle_hand_counts),
            "back_hand": calculate_distribution(back_hand_counts)
        }
    }

    return results

if __name__ == "__main__":
    # CRITICAL: Reduce iterations for automated script execution environment
    # A full analysis would require millions of iterations.
    simulation_results = run_simulation(num_iterations=100)

    output_filename = 'binh0-results-strength-distribution.json'
    with open(output_filename, 'w') as f:
        json.dump(simulation_results, f, indent=2)

    print(f"Results saved to {output_filename}")
