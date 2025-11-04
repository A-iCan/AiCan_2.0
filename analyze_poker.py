import json
from math import comb

def poker_hand_distribution():
    """
    Calculates the probability distribution of poker hands.
    """
    total_hands = comb(52, 5)

    # Royal Flush
    royal_flush = 4

    # Straight Flush
    straight_flush = 10 * 4 - royal_flush

    # Four of a Kind
    four_of_a_kind = 13 * comb(4, 4) * 48

    # Full House
    full_house = 13 * comb(4, 3) * 12 * comb(4, 2)

    # Flush
    flush = comb(13, 5) * 4 - (10 * 4)

    # Straight
    straight = 10 * (4**5) - (10 * 4)

    # Three of a Kind
    three_of_a_kind = 13 * comb(4, 3) * comb(12, 2) * (4**2)

    # Two Pair
    two_pair = comb(13, 2) * (comb(4, 2)**2) * 11 * 4

    # One Pair
    one_pair = 13 * comb(4, 2) * comb(12, 3) * (4**3)

    # High Card
    high_card = total_hands - (royal_flush + straight_flush + four_of_a_kind + full_house + flush + straight + three_of_a_kind + two_pair + one_pair)

    distribution = {
        "royal_flush": {"count": royal_flush, "probability": royal_flush / total_hands},
        "straight_flush": {"count": straight_flush, "probability": straight_flush / total_hands},
        "four_of_a_kind": {"count": four_of_a_kind, "probability": four_of_a_kind / total_hands},
        "full_house": {"count": full_house, "probability": full_house / total_hands},
        "flush": {"count": flush, "probability": flush / total_hands},
        "straight": {"count": straight, "probability": straight / total_hands},
        "three_of_a_kind": {"count": three_of_a_kind, "probability": three_of_a_kind / total_hands},
        "two_pair": {"count": two_pair, "probability": two_pair / total_hands},
        "one_pair": {"count": one_pair, "probability": one_pair / total_hands},
        "high_card": {"count": high_card, "probability": high_card / total_hands}
    }

    return distribution

if __name__ == "__main__":
    distribution = poker_hand_distribution()
    with open("binh0-results-strength-distribution.json", "w") as f:
        json.dump(distribution, f, indent=4)
    print("Poker hand distribution analysis saved to binh0-results-strength-distribution.json")
