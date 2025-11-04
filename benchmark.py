
import json
import time
import random
import os
import tracemalloc

def simulate_game():
    """
    Simulates a single game of Binh Xap Xam.
    This is a simplified version for performance benchmarking.
    """
    ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
    suits = ['Hearts', 'Diamonds', 'Clubs', 'Spades']
    deck = [f'{rank} of {suit}' for rank in ranks for suit in suits]
    random.shuffle(deck)

    players = [[] for _ in range(4)]
    for i in range(13):
        for j in range(4):
            players[j].append(deck.pop())

def run_benchmark():
    """
    Runs the Binh Xap Xam simulation benchmark.
    """
    num_games = 10000

    tracemalloc.start()
    start_time = time.time()

    for _ in range(num_games):
        simulate_game()

    end_time = time.time()
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    duration = end_time - start_time

    results = {
        "num_games": num_games,
        "total_time_seconds": duration,
        "average_time_per_game_seconds": duration / num_games,
        "peak_memory_usage_bytes": peak,
        "peak_memory_usage_mb": peak / (1024 * 1024)
    }

    with open('binh0-results-performance.json', 'w') as f:
        json.dump(results, f, indent=4)

    print(f"Benchmark results saved to binh0-results-performance.json")

if __name__ == "__main__":
    run_benchmark()
