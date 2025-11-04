import json
import random
import time

# --- Constants ---
NUM_HANDS = 50000
HAND_SIZE = 13
SUITS = ['S', 'H', 'D', 'C']
RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
DECK_CONFIGURATIONS = [1, 2, 4, 6, 8]
VALIDATION_TOLERANCE = 0.015
OUTPUT_FILENAME = "phase3-results-suite2.json"

def create_deck():
    """Creates a standard 52-card deck."""
    return [rank + suit for rank in RANKS for suit in SUITS]

def is_hand_valid(hand):
    """
    Checks if a hand is "valid".
    For this simulation, a valid hand is defined as one containing at least one Ace.
    """
    for card in hand:
        if card.startswith('A'):
            return True
    return False

def run_simulation_for_config(num_decks):
    """
    Runs a full simulation for a given number of decks, dealing 50,000 hands
    and returning the rate of valid hands.
    """
    print(f"Executing simulation for {num_decks}-deck configuration...")
    start_time = time.time()

    # Create the multi-deck pack
    full_deck = create_deck() * num_decks

    # The hand size cannot be larger than the total number of cards
    if HAND_SIZE > len(full_deck):
        raise ValueError(f"Hand size ({HAND_SIZE}) is larger than the deck size ({len(full_deck)}).")

    valid_hand_count = 0
    for i in range(NUM_HANDS):
        # Shuffle and deal a new hand
        random.shuffle(full_deck)
        hand = full_deck[:HAND_SIZE]

        if is_hand_valid(hand):
            valid_hand_count += 1

    end_time = time.time()
    print(f"  -> Completed in {end_time - start_time:.2f} seconds.")

    return valid_hand_count / NUM_HANDS

def main():
    """
    Main function to run the entire simulation suite, establish a baseline,
    validate results, and generate the final JSON output.
    """
    print("--- Starting Phase 3 Suite 2 Card Simulation ---")

    simulation_results = []
    baseline_rate = 0.0

    # --- Step 1: Run 1-deck simulation to establish the baseline ---
    baseline_rate = run_simulation_for_config(1)
    print(f"\nEstablished baseline verification rate from 1-deck simulation: {baseline_rate:.5f}\n")

    # Add the baseline result to our collection
    simulation_results.append({
        "deck_configuration": "1-deck",
        "hands_simulated": NUM_HANDS,
        "verification_rate": round(baseline_rate, 5),
        "gate_2_1_validation": {
            "status": "BASELINE",
            "details": "This result is the baseline for comparison."
        }
    })

    # --- Step 2: Run simulations for the other multi-deck configurations ---
    for decks in DECK_CONFIGURATIONS[1:]:
        verification_rate = run_simulation_for_config(decks)

        # Validate the result against the baseline
        is_within_gate = abs(verification_rate - baseline_rate) <= (baseline_rate * VALIDATION_TOLERANCE)

        # Create a dynamic details string
        if is_within_gate:
            details_string = f"Result ({verification_rate:.5f}) is within +/-{VALIDATION_TOLERANCE*100:.1f}% of baseline ({baseline_rate:.5f})."
        else:
            details_string = f"Result ({verification_rate:.5f}) is NOT within +/-{VALIDATION_TOLERANCE*100:.1f}% of baseline ({baseline_rate:.5f})."

        simulation_results.append({
            "deck_configuration": f"{decks}-deck",
            "hands_simulated": NUM_HANDS,
            "verification_rate": round(verification_rate, 5),
            "gate_2_1_validation": {
                "status": "PASS" if is_within_gate else "FAIL",
                "details": details_string
            }
        })

    # --- Step 3: Assemble and write the final JSON output ---
    final_output = {
        "suite_name": "Phase 3 Suite 2 (Multi-Deck) - Actual Simulation",
        "baseline_verification_rate": round(baseline_rate, 5),
        "validation_tolerance_percent": VALIDATION_TOLERANCE * 100,
        "simulation_parameters": {
            "hands_per_configuration": NUM_HANDS,
            "hand_size": HAND_SIZE,
            "valid_hand_definition": "A hand containing at least one Ace."
        },
        "results": simulation_results
    }

    with open(OUTPUT_FILENAME, 'w') as f:
        json.dump(final_output, f, indent=2)

    print(f"\n--- Simulation Complete ---")
    print(f"Successfully generated real simulation results and saved to '{OUTPUT_FILENAME}'")

if __name__ == "__main__":
    main()
