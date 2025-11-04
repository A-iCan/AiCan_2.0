import json
import random

# The deck of cards
DECK = list(range(1, 11))

def run_game(arrangement):
    """
    Simulates a single game run.
    The game is to draw the first 3 cards from the arrangement.
    The player wins if the sum of the cards is greater than 24.
    """
    return sum(arrangement[:3]) > 24

def create_random_arrangement():
    """
    Creates a random arrangement by shuffling the deck.
    """
    shuffled_deck = DECK.copy()
    random.shuffle(shuffled_deck)
    return shuffled_deck

def create_optimized_arrangement():
    """
    Creates an optimized arrangement by sorting the deck in descending order.
    """
    return sorted(DECK, reverse=True)

def main():
    """
    Main function to run the Gate 2.0 validation.
    """
    num_games = 1000
    random_wins = 0
    optimized_wins = 0

    for _ in range(num_games):
        # Run with random arrangement
        random_arrangement = create_random_arrangement()
        if run_game(random_arrangement):
            random_wins += 1

        # Run with optimized arrangement
        optimized_arrangement = create_optimized_arrangement()
        if run_game(optimized_arrangement):
            optimized_wins += 1

    random_win_rate = random_wins / num_games
    optimized_win_rate = optimized_wins / num_games
    win_rate_improvement = optimized_win_rate - random_win_rate

    results = {
        "random_win_rate": random_win_rate,
        "optimized_win_rate": optimized_win_rate,
        "win_rate_improvement": win_rate_improvement,
        "gate2_passed": win_rate_improvement >= 0.15
    }

    with open("binh0-results-gate2.json", "w") as f:
        json.dump(results, f, indent=4)

    print("Results saved to binh0-results-gate2.json")

if __name__ == "__main__":
    main()
