/**
 * V6 GTO-Ops: State & Action Abstraction
 * 
 * Provides state abstraction and action space definition for Binh Xap Xam.
 * Used by MCTS and CFR algorithms to reduce the game tree size.
 * 
 * Features:
 * - State abstraction (bucket similar states)
 * - Action abstraction (group similar actions)
 * - Efficient state representation
 */

import { Arrangement, Card } from '@bxz/engine/types';

/**
 * Abstracted game state representation
 * 
 * Reduces the full game state to a compact representation
 * suitable for game tree algorithms.
 */
export interface AbstractState {
  /** Hash of the state for quick lookup */
  hash: string;
  
  /** My arrangement abstraction */
  myArrangementHash: string;
  
  /** Opponent cards abstraction (without revealing exact cards) */
  opponentCardsHash: string;
  
  /** Game phase (early/mid/late) */
  phase: 'early' | 'mid' | 'late';
}

/**
 * Action in the game tree
 * 
 * Represents a decision point (arrangement choice).
 */
export interface GameAction {
  /** Arrangement chosen */
  arrangement: Arrangement;
  
  /** Action hash for abstraction */
  hash: string;
  
  /** Estimated value of this action */
  estimatedValue?: number;
}

/**
 * State abstraction manager
 */
export class StateAbstraction {
  /**
   * Create abstract state from concrete game state
   */
  abstractState(
    myArrangement: Arrangement,
    opponentCards: Card[],
    phase: 'early' | 'mid' | 'late' = 'mid'
  ): AbstractState {
    return {
      hash: this.computeStateHash(myArrangement, opponentCards),
      myArrangementHash: this.computeArrangementHash(myArrangement),
      opponentCardsHash: this.computeCardsHash(opponentCards),
      phase,
    };
  }

  /**
   * Compute state hash
   */
  private computeStateHash(myArrangement: Arrangement, opponentCards: Card[]): string {
    const myHash = this.computeArrangementHash(myArrangement);
    const oppHash = this.computeCardsHash(opponentCards);
    return `${myHash}:${oppHash}`;
  }

  /**
   * Compute arrangement hash (abstracted)
   */
  private computeArrangementHash(arrangement: Arrangement): string {
    // Abstract by hand strength rather than exact cards
    const backStrength = this.computeHandStrength(arrangement.back);
    const middleStrength = this.computeHandStrength(arrangement.middle);
    const frontStrength = this.computeHandStrength(arrangement.front);
    return `${backStrength}:${middleStrength}:${frontStrength}`;
  }

  /**
   * Compute cards hash (abstracted)
   */
  private computeCardsHash(cards: Card[]): string {
    // Abstract by rank distribution rather than exact cards
    const rankCounts = new Map<number, number>();
    for (const card of cards) {
      rankCounts.set(card.r, (rankCounts.get(card.r) ?? 0) + 1);
    }
    const sorted = Array.from(rankCounts.entries())
      .sort((a, b) => b[1] - a[1] || b[0] - a[0])
      .map(([rank, count]) => `${rank}x${count}`)
      .join(',');
    return sorted;
  }

  /**
   * Compute hand strength abstraction
   */
  private computeHandStrength(cards: Card[]): string {
    // Simple abstraction: count high cards
    const highCards = cards.filter(c => c.r >= 11).length;
    const pairs = this.countPairs(cards);
    return `${highCards}H:${pairs}P`;
  }

  /**
   * Count pairs in hand
   */
  private countPairs(cards: Card[]): number {
    const rankCounts = new Map<number, number>();
    for (const card of cards) {
      rankCounts.set(card.r, (rankCounts.get(card.r) ?? 0) + 1);
    }
    let pairs = 0;
    for (const count of rankCounts.values()) {
      pairs += Math.floor(count / 2);
    }
    return pairs;
  }
}

/**
 * Action abstraction manager
 */
export class ActionAbstraction {
  /**
   * Abstract actions (arrangements) into equivalence classes
   */
  abstractActions(arrangements: Arrangement[]): GameAction[] {
    return arrangements.map(arr => ({
      arrangement: arr,
      hash: this.computeActionHash(arr),
    }));
  }

  /**
   * Compute action hash
   */
  private computeActionHash(arrangement: Arrangement): string {
    const backStrength = this.computeHandStrength(arrangement.back);
    const middleStrength = this.computeHandStrength(arrangement.middle);
    const frontStrength = this.computeHandStrength(arrangement.front);
    return `${backStrength}:${middleStrength}:${frontStrength}`;
  }

  /**
   * Compute hand strength for abstraction
   */
  private computeHandStrength(cards: Card[]): string {
    const highCards = cards.filter(c => c.r >= 11).length;
    const pairs = this.countPairs(cards);
    return `${highCards}H:${pairs}P`;
  }

  /**
   * Count pairs
   */
  private countPairs(cards: Card[]): number {
    const rankCounts = new Map<number, number>();
    for (const card of cards) {
      rankCounts.set(card.r, (rankCounts.get(card.r) ?? 0) + 1);
    }
    let pairs = 0;
    for (const count of rankCounts.values()) {
      pairs += Math.floor(count / 2);
    }
    return pairs;
  }
}

