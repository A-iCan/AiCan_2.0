
import json
import random

def get_deck():
    """Creates a standard 52-card deck."""
    ranks = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
    suits = ['H', 'D', 'C', 'S']
    return [rank for rank in ranks for _ in suits]

def get_card_value(card):
    """Gets the Blackjack value of a card."""
    if card in ['J', 'Q', 'K']:
        return 10
    if card == 'A':
        return 11
    return int(card)

def get_hi_lo_count(card):
    """Gets the Hi-Lo count value for a card."""
    rank = get_card_value(card)
    if 2 <= rank <= 6:
        return 1
    if 7 <= rank <= 9:
        return 0
    return -1

class BlackjackSimulation:
    def __init__(self, num_decks, num_hands, penetration_levels):
        self.num_decks = num_decks
        self.num_hands = num_hands
        self.penetration_levels = penetration_levels
        self.shoe = []

    def shuffle_shoe(self):
        """Initializes and shuffles the shoe."""
        self.shoe = get_deck() * self.num_decks
        random.shuffle(self.shoe)

    def run_simulation_for_penetration(self, penetration):
        """Runs the simulation for a single penetration level."""
        mae_sum = 0
        hands_played = 0

        while hands_played < self.num_hands:
            self.shuffle_shoe()

            running_count = 0
            cards_dealt = 0

            shuffle_point = int(len(self.shoe) * penetration)

            while cards_dealt < shuffle_point:
                if len(self.shoe) < 2:
                    break

                # Calculate perfect true count *before* dealing
                remaining_decks_before_deal = len(self.shoe) / 52.0
                if remaining_decks_before_deal > 0:
                    perfect_running_count = sum(get_hi_lo_count(card) for card in self.shoe)
                    perfect_true_count = perfect_running_count / remaining_decks_before_deal
                else:
                    perfect_true_count = 0

                card1 = self.shoe.pop()
                card2 = self.shoe.pop()
                cards_dealt += 2

                running_count += get_hi_lo_count(card1)
                running_count += get_hi_lo_count(card2)

                remaining_decks_after_deal = len(self.shoe) / 52.0
                if remaining_decks_after_deal > 0:
                    player_true_count = running_count / remaining_decks_after_deal
                else:
                    player_true_count = 0

                mae_sum += abs(player_true_count - perfect_true_count)
                hands_played += 1

                if hands_played >= self.num_hands:
                    break

        return mae_sum / hands_played if hands_played > 0 else 0

    def simulate(self):
        results = {}
        for penetration in self.penetration_levels:
            final_mae = self.run_simulation_for_penetration(penetration)
            results[f"penetration_{int(penetration*100)}"] = {
                "true_count_mae": round(final_mae, 4),
                "hands_simulated": self.num_hands
            }

        gate_passed = all(
            res["true_count_mae"] <= 0.15 for res in results.values()
        )

        output = {
            "simulation_parameters": {
                "num_decks": self.num_decks,
                "num_hands_per_level": self.num_hands,
                "penetration_levels": self.penetration_levels
            },
            "results": results,
            "gate_3_1_validation_passed": gate_passed
        }

        with open("phase3-results-suite3.json", "w") as f:
            json.dump(output, f, indent=2)

if __name__ == "__main__":
    simulation = BlackjackSimulation(
        num_decks=6,
        num_hands=20000,
        penetration_levels=[0.50, 0.65, 0.75, 0.85]
    )
    simulation.simulate()
    print("Simulation complete. Results written to phase3-results-suite3.json")
