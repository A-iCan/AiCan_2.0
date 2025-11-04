import collections

# Constants for card ranks and suits
RANKS = '23456789TJQKA'
SUITS = 'HDCS'

RANK_MAP = {rank: i for i, rank in enumerate(RANKS, 2)}
RANK_MAP['T'] = 10
RANK_MAP['J'] = 11
RANK_MAP['Q'] = 12
RANK_MAP['K'] = 13
RANK_MAP['A'] = 14


def get_hand_strength(hand):
    """
    Calculates the strength of a 5-card poker hand.

    Args:
        hand: A list of 5 strings representing cards, e.g., ['AS', 'KD', '5C', '3H', '2S'].

    Returns:
        A tuple representing the hand's strength, where the first element is the
        hand rank (e.g., 9 for Royal Flush, 0 for High Card) and subsequent
        elements are tie-breaker ranks.
    """
    if len(hand) != 5:
        raise ValueError("Hand must contain 5 cards.")

    # Parse hand into ranks and suits
    ranks = sorted([RANK_MAP[card[0]] for card in hand], reverse=True)
    suits = {card[1] for card in hand}

    is_flush = len(suits) == 1
    # Ace-low straight (A, 2, 3, 4, 5) is a special case
    is_straight = (max(ranks) - min(ranks) == 4 and len(set(ranks)) == 5) or (ranks == [14, 5, 4, 3, 2])

    # Check for hand ranks from highest to lowest
    if is_straight and is_flush:
        if ranks == [14, 13, 12, 11, 10]: # Royal Flush (Ace-high straight flush)
            return (9, tuple(ranks))
        return (8, tuple(ranks)) # Straight Flush

    rank_counts = collections.Counter(ranks)
    counts = sorted(rank_counts.values(), reverse=True)
    major_ranks = sorted(rank_counts, key=lambda r: (rank_counts[r], r), reverse=True)

    if counts == [4, 1]:
        return (7, tuple(major_ranks)) # Four of a Kind

    if counts == [3, 2]:
        return (6, tuple(major_ranks)) # Full House

    if is_flush:
        return (5, tuple(ranks)) # Flush

    if is_straight:
        # Handle Ace-low straight tiebreaker by treating Ace as 1
        if ranks == [14, 5, 4, 3, 2]:
            return (4, (5, 4, 3, 2, 1))
        return (4, tuple(ranks)) # Straight

    if counts == [3, 1, 1]:
        return (3, tuple(major_ranks)) # Three of a Kind

    if counts == [2, 2, 1]:
        return (2, tuple(major_ranks)) # Two Pair

    if counts == [2, 1, 1, 1]:
        return (1, tuple(major_ranks)) # One Pair

    return (0, tuple(ranks)) # High Card
