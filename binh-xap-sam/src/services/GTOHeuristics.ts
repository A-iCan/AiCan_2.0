/**
 * GTO (Game Theory Optimal) Heuristics for Binh Xap Sam
 *
 * Implements fast-path heuristics for common hand structures,
 * based on the analysis in docs/BSX_STRATEGY_INTEGRATION_REVIEW.md.
 *
 * @module services/GTOHeuristics
 */

import { Card, Arrangement } from '../types/chinesePoker';
import { HandEvaluator, IEvaluator } from './HandEvaluator';
import { getRankValue } from './GameConstants';

export class GTOHeuristics {
  private readonly evaluator: IEvaluator;

  constructor(evaluator?: IEvaluator) {
    this.evaluator = evaluator || new HandEvaluator();
  }

  /**
   * Attempts to apply a GTO heuristic to a given set of 13 cards.
   *
   * @param cards The 13 cards to arrange.
   * @returns An optimal arrangement if a heuristic applies, otherwise null.
   */
  public apply(cards: Card[]): Arrangement | null {
    if (cards.length !== 13) {
      return null;
    }

    const fivePairArrangement = this.applyFivePairHeuristic(cards);
    if (fivePairArrangement) {
      return fivePairArrangement;
    }

    return null;
  }

  /**
   * Applies the "5-Pair Setting" rule.
   * (Highest Pair + Highest Kicker) / Front
   * (3rd & 4th pairs) / Middle
   * (2nd & 5th pairs) / Back
   *
   * @param cards The 13 cards.
   * @returns An arrangement if the heuristic applies, otherwise null.
   */
  private applyFivePairHeuristic(cards: Card[]): Arrangement | null {
    const ranks = cards.map(c => c.rank);
    const rankCounts = ranks.reduce((acc, rank) => {
      acc[rank] = (acc[rank] || 0) + 1;
      return acc;
    }, {} as Record<string, number>);

    const pairs = Object.entries(rankCounts)
      .filter(([, count]) => count === 2)
      .map(([rank]) => rank);

    if (pairs.length !== 5) {
      return null;
    }

    // Sort pairs by rank (descending)
    pairs.sort((a, b) => getRankValue(b) - getRankValue(a));

    const [p1, p2, p3, p4, p5] = pairs;

    const remainingCards = cards.filter(c => !pairs.includes(c.rank));
    remainingCards.sort((a, b) => getRankValue(b.rank) - getRankValue(a.rank));

    const [kicker1, kicker2, kicker3] = remainingCards;

    const frontHandCards = [...this.getCardsByRank(cards, p1), kicker1];
    const middleHandCards = [...this.getCardsByRank(cards, p3), ...this.getCardsByRank(cards, p4), kicker2];
    const backHandCards = [...this.getCardsByRank(cards, p2), ...this.getCardsByRank(cards, p5), kicker3];

    const arrangement: Arrangement = {
        front: { cards: frontHandCards, score: this.evaluator.calculateHandStrength({cards: frontHandCards}) },
        middle: { cards: middleHandCards, score: this.evaluator.calculateHandStrength({cards: middleHandCards}) },
        back: { cards: backHandCards, score: this.evaluator.calculateHandStrength({cards: backHandCards}) },
        isFoul: false // Assuming the heuristic produces a valid arrangement
    };

    return arrangement;
  }

  private getCardsByRank(cards: Card[], rank: string): Card[] {
    return cards.filter(c => c.rank === rank);
  }
}
