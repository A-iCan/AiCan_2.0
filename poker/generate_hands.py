import itertools
import json
from poker.hand_strength import get_hand_strength, RANKS, SUITS

def generate_all_hands():
    """
    Generates all possible 5-card poker hands, calculates their strength,
    and writes the results to a JSON file.
    """
    deck = [rank + suit for rank in RANKS for suit in SUITS]
    all_hands = itertools.combinations(deck, 5)

    results = []
    for i, hand in enumerate(all_hands):
        hand = list(hand)
        strength = get_hand_strength(hand)
        results.append({
            "hand": hand,
            "strength": strength
        })
        if (i + 1) % 100000 == 0:
            print(f"Processed {i + 1} hands...")

    print("Writing results to binh0-results-gate1.json...")
    with open('binh0-results-gate1.json', 'w') as f:
        json.dump(results, f, indent=2)
    print("Done.")

if __name__ == '__main__':
    generate_all_hands()
