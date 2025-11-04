// ts-llm-notion-agent/src/SimulationEngine.ts

import * as fs from 'fs';

// --- Data Structures ---

type Suit = '♠' | '♥' | '♦' | '♣';
type Rank = '2' | '3' | '4' | '5' | '6' | '7' | '8' | '9' | '10' | 'J' | 'Q' | 'K' | 'A';

interface Card {
  suit: Suit;
  rank: Rank;
}

interface Hand {
  front: Card[]; // 3 cards
  middle: Card[]; // 5 cards
  back: Card[]; // 5 cards
}

interface SimulationResult {
  totalHands: number;
  optimizedStrategyWins: number;
  randomStrategyWins: number;
  draws: number;
  winRate: {
    optimized: string;
    random: string;
  };
  handStrengthStats: {
    optimized: { [key: string]: number };
    random: { [key: string]: number };
  };
  arrangementEfficiency: {
    optimizedFouls: number;
    randomFouls: number;
  };
}

const SUITS: Suit[] = ['♠', '♥', '♦', '♣'];
const RANKS: Rank[] = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A'];
const RANK_VALUE: { [key in Rank]: number } = {
  '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7, '8': 8, '9': 9, '10': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
};

class SimulationEngine {
  private deck: Card[];

  constructor() {
    this.deck = this.createDeck();
  }

  private createDeck(): Card[] {
    const newDeck: Card[] = [];
    for (const suit of SUITS) {
      for (const rank of RANKS) {
        newDeck.push({ suit, rank });
      }
    }
    return newDeck;
  }

  private shuffleDeck(): void {
    for (let i = this.deck.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [this.deck[i], this.deck[j]] = [this.deck[j], this.deck[i]];
    }
  }

  // --- Hand Evaluation Logic (Simplified) ---
  // NOTE: This is a highly simplified hand evaluation based on the sum of card ranks.
  // A proper implementation for a game like Chinese Poker would require complex logic
  // to detect pairs, straights, flushes, etc. The results of this simulation are
  // illustrative and based on this simplified model.
  private getHandStrength(cards: Card[]): number {
    if (cards.length === 0) return 0;
    // Simple strength: sum of rank values
    return cards.reduce((sum, card) => sum + RANK_VALUE[card.rank], 0);
  }

  private isFouled(hand: Hand): boolean {
      const backStrength = this.getHandStrength(hand.back);
      const middleStrength = this.getHandStrength(hand.middle);
      const frontStrength = this.getHandStrength(hand.front);
      return backStrength < middleStrength || middleStrength < frontStrength;
  }

  // --- Arrangement Strategies ---

  private arrangeRandomly(cards: Card[]): Hand {
    const shuffled = [...cards].sort(() => Math.random() - 0.5);
    return {
      front: shuffled.slice(0, 3),
      middle: shuffled.slice(3, 8),
      back: shuffled.slice(8, 13),
    };
  }

  private arrangeOptimized(cards: Card[]): Hand {
    // Simplified optimized strategy: sort by rank and place strongest cards in the back.
    const sorted = [...cards].sort((a, b) => RANK_VALUE[b.rank] - RANK_VALUE[a.rank]);
    return {
      back: sorted.slice(0, 5),
      middle: sorted.slice(5, 10),
      front: sorted.slice(10, 13),
    };
  }

  // --- Comparison Logic ---

  private compareHands(hand1: Hand, hand2: Hand): number {
      let score1 = 0;
      let score2 = 0;

      const strength1_front = this.getHandStrength(hand1.front);
      const strength1_middle = this.getHandStrength(hand1.middle);
      const strength1_back = this.getHandStrength(hand1.back);

      const strength2_front = this.getHandStrength(hand2.front);
      const strength2_middle = this.getHandStrength(hand2.middle);
      const strength2_back = this.getHandStrength(hand2.back);

      if (strength1_front > strength2_front) score1++; else if (strength2_front > strength1_front) score2++;
      if (strength1_middle > strength2_middle) score1++; else if (strength2_middle > strength1_middle) score2++;
      if (strength1_back > strength2_back) score1++; else if (strength2_back > strength1_back) score2++;

      if (score1 > score2) return 1;
      if (score2 > score1) return -1;
      return 0; // Draw
  }

  // --- Main Simulation ---

  public run(iterations: number = 10000): SimulationResult {
    const results: SimulationResult = {
      totalHands: iterations,
      optimizedStrategyWins: 0,
      randomStrategyWins: 0,
      draws: 0,
      winRate: { optimized: '0.00%', random: '0.00%' },
      handStrengthStats: { optimized: {}, random: {} },
      arrangementEfficiency: { optimizedFouls: 0, randomFouls: 0 },
    };

    for (let i = 0; i < iterations; i++) {
        this.shuffleDeck();
        const player1Cards = this.deck.slice(0, 13);
        const player2Cards = this.deck.slice(13, 26); // Corrected dealing logic

        const optimizedHand = this.arrangeOptimized(player1Cards);
        const randomHand = this.arrangeRandomly(player2Cards);

        // Populate hand strength stats
        const recordStrength = (stats: { [key: string]: number }, hand: Hand) => {
          const front = this.getHandStrength(hand.front).toString();
          const middle = this.getHandStrength(hand.middle).toString();
          const back = this.getHandStrength(hand.back).toString();
          stats[front] = (stats[front] || 0) + 1;
          stats[middle] = (stats[middle] || 0) + 1;
          stats[back] = (stats[back] || 0) + 1;
        };
        recordStrength(results.handStrengthStats.optimized, optimizedHand);
        recordStrength(results.handStrengthStats.random, randomHand);

        const optimizedFouled = this.isFouled(optimizedHand);
        const randomFouled = this.isFouled(randomHand);

        if (optimizedFouled) results.arrangementEfficiency.optimizedFouls++;
        if (randomFouled) results.arrangementEfficiency.randomFouls++;

        let outcome;
        if(optimizedFouled && !randomFouled) {
            outcome = -1; // Random wins
        } else if (!optimizedFouled && randomFouled) {
            outcome = 1; // Optimized wins
        } else if (optimizedFouled && randomFouled) {
            outcome = 0; // Draw (both fouled)
        } else {
            outcome = this.compareHands(optimizedHand, randomHand);
        }

        if (outcome === 1) {
            results.optimizedStrategyWins++;
        } else if (outcome === -1) {
            results.randomStrategyWins++;
        } else {
            results.draws++;
        }
    }

    results.winRate.optimized = `${((results.optimizedStrategyWins / iterations) * 100).toFixed(2)}%`;
    results.winRate.random = `${((results.randomStrategyWins / iterations) * 100).toFixed(2)}%`;

    this.saveResults(results);
    return results;
  }

  private saveResults(results: SimulationResult) {
      const outputPath = 'binh0-results-simulation.json';
      try {
          fs.writeFileSync(outputPath, JSON.stringify(results, null, 2));
          console.log(`Simulation results saved to ${outputPath}`);
      } catch (error) {
          console.error(`Failed to save results: ${error}`);
      }
  }
}

export default SimulationEngine;
