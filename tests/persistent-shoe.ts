/**
 * PersistentShoe: Card Shoe with Hi-Lo Card Counting
 *
 * Implements a realistic blackjack shoe that:
 * 1. Persists across multiple hands (doesn't reset per hand)
 * 2. Tracks Hi-Lo running count (+1 for 2-6, 0 for 7-9, -1 for T-A)
 * 3. Implements deck penetration threshold (reset at 80%)
 * 4. Calculates true count based on remaining decks
 */

import { createCard } from '../lib/blackjack.js';
import type { Card } from '../lib/types.js';

export class PersistentShoe {
  private cards: Card[] = [];
  private cardsDealt: number = 0;
  private runningCount: number = 0;
  private readonly deckCount: number;
  private readonly totalCards: number;
  private readonly penetrationThreshold: number = 0.80; // Reset at 80% dealt

  constructor(deckCount: number) {
    this.deckCount = deckCount;
    this.totalCards = deckCount * 52;
    this.initializeDeck();
  }

  /**
   * Initialize deck with all cards
   * Standard 52-card deck per deck in shoe
   */
  private initializeDeck(): void {
    const ranks: Array<'A' | '2' | '3' | '4' | '5' | '6' | '7' | '8' | '9' | 'T' | 'J' | 'Q' | 'K'> = [
      'A', '2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K'
    ];

    // Create cards for each deck
    for (let d = 0; d < this.deckCount; d++) {
      for (const rank of ranks) {
        this.cards.push(createCard(rank));
      }
    }

    // Shuffle using Fisher-Yates algorithm
    this.shuffle();
  }

  /**
   * Fisher-Yates shuffle algorithm
   */
  private shuffle(): void {
    for (let i = this.cards.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [this.cards[i], this.cards[j]] = [this.cards[j], this.cards[i]];
    }
  }

  /**
   * Draw a single card from the shoe
   * Updates running count using Hi-Lo system
   * Triggers reshuffle if penetration threshold reached
   */
  public drawCard(): Card {
    if (this.cardsDealt >= this.cards.length) {
      this.reset();
    }

    const card = this.cards[this.cardsDealt];
    this.cardsDealt++;

    // Update running count using Hi-Lo system
    this.updateRunningCount(card);

    // Check if penetration threshold reached
    if (this.getPenetration() >= this.penetrationThreshold) {
      this.reset();
    }

    return card;
  }

  /**
   * Update running count based on Hi-Lo card counting system
   * +1: Cards 2-6 (good for player)
   * 0:  Cards 7-9 (neutral)
   * -1: Cards T-A (good for dealer)
   */
  private updateRunningCount(card: Card): void {
    if (['2', '3', '4', '5', '6'].includes(card.rank)) {
      this.runningCount++;
    } else if (['T', 'J', 'Q', 'K', 'A'].includes(card.rank)) {
      this.runningCount--;
    }
    // 7, 8, 9 are neutral (no change)
  }

  /**
   * Get current running count
   */
  public getRunningCount(): number {
    return this.runningCount;
  }

  /**
   * Calculate true count: running count / decks remaining
   */
  public getTrueCount(): number {
    const decksRemaining = this.getDecksRemaining();
    const effective = Math.max(decksRemaining, 0.5); // Floor at 0.5 to avoid spikes
    return this.runningCount / effective;
  }

  /**
   * Get number of decks remaining in shoe
   */
  public getDecksRemaining(): number {
    const cardsRemaining = this.totalCards - this.cardsDealt;
    return cardsRemaining / 52;
  }

  /**
   * Get penetration: percentage of deck dealt
   */
  public getPenetration(): number {
    return this.cardsDealt / this.totalCards;
  }

  /**
   * Get number of cards remaining in shoe
   */
  public getCardsRemaining(): number {
    return this.totalCards - this.cardsDealt;
  }

  /**
   * Reset shoe (reshuffle and reset count)
   * Called when:
   * 1. Deck runs out
   * 2. Penetration threshold reached (80%)
   */
  public reset(): void {
    this.cards = [];
    this.cardsDealt = 0;
    this.runningCount = 0;
    this.initializeDeck();
  }

  /**
   * Get detailed shoe state for debugging
   */
  public getState(): {
    cardsDealt: number;
    cardsRemaining: number;
    runningCount: number;
    trueCount: number;
    decksRemaining: number;
    penetration: number;
  } {
    return {
      cardsDealt: this.cardsDealt,
      cardsRemaining: this.getCardsRemaining(),
      runningCount: this.runningCount,
      trueCount: this.getTrueCount(),
      decksRemaining: this.getDecksRemaining(),
      penetration: this.getPenetration(),
    };
  }
}
