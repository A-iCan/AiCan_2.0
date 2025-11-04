// ts-llm-notion-agent/src/GameEngine.ts

import { Card, HandEvaluator, Rank } from './HandEvaluator.js';

export class Player {
  public hand: Card[];
  constructor() {
    this.hand = [];
  }

  public arrangeHands(): { front: Card[], middle: Card[], back: Card[] } {
    // Random arrangement strategy
    this.hand.sort(() => Math.random() - 0.5);
    return {
      front: this.hand.slice(0, 3),
      middle: this.hand.slice(3, 8),
      back: this.hand.slice(8, 13)
    };
  }

  public arrangeHandsOptimized(): { front: Card[], middle: Card[], back: Card[] } {
    try {
      const all5CardHands = this.getCombinations(this.hand, 5);
      let bestBackHand: Card[] = [];
      let bestBackHandValue = -1;

      for (const hand of all5CardHands) {
        const { value } = HandEvaluator.evaluateHand(hand);
        if (value > bestBackHandValue) {
          bestBackHand = hand;
          bestBackHandValue = value;
        }
      }

      const remainingCards = this.hand.filter(c => !bestBackHand.includes(c));
      const all5CardMiddleHands = this.getCombinations(remainingCards, 5);
      let bestMiddleHand: Card[] = [];
      let bestMiddleHandValue = -1;

      for (const hand of all5CardMiddleHands) {
        const { value } = HandEvaluator.evaluateHand(hand);
        if (value > bestMiddleHandValue) {
          bestMiddleHand = hand;
          bestMiddleHandValue = value;
        }
      }

      const frontHand = remainingCards.filter(c => !bestMiddleHand.includes(c));

      // Basic validation to ensure hands are validly arranged.
      const frontValue = HandEvaluator.evaluateHand(frontHand).value;
      if (bestBackHandValue < bestMiddleHandValue || bestMiddleHandValue < frontValue) {
        // This simple greedy strategy might fail. If so, fall back to a safe random arrangement.
        return this.arrangeHands();
      }

      return {
        front: frontHand,
        middle: bestMiddleHand,
        back: bestBackHand
      };
    } catch (e) {
      console.error("Error in arrangeHandsOptimized, falling back to random", e);
      return this.arrangeHands();
    }
  }

  private getCombinations<T>(array: T[], size: number): T[][] {
    const result: T[][] = [];
    function combine(current: T[], start: number) {
      if (current.length === size) {
        result.push(current);
        return;
      }
      for (let i = start; i < array.length; i++) {
        combine([...current, array[i]], i + 1);
      }
    }
    combine([], 0);
    return result;
  }
}

export class GameEngine {
  private deck: Card[];
  private players: Player[];

  constructor(numPlayers: number) {
    this.deck = this.createDeck();
    this.players = Array.from({ length: numPlayers }, () => new Player());
  }

  private createDeck(): Card[] {
    const deck: Card[] = [];
    for (let suit = 0; suit < 4; suit++) {
      for (let rank = 0; rank < 13; rank++) {
        deck.push({ rank, suit });
      }
    }
    return deck;
  }

  public shuffleDeck(): void {
    for (let i = this.deck.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [this.deck[i], this.deck[j]] = [this.deck[j], this.deck[i]];
    }
  }

  public dealCards(): void {
    this.shuffleDeck();
    this.players.forEach(p => p.hand = []);
    for (let i = 0; i < 13; i++) {
      for (const player of this.players) {
        player.hand.push(this.deck.pop()!);
      }
    }
  }

  public getPlayers(): Player[] {
    return this.players;
  }
}
