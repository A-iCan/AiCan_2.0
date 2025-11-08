/**
 * Dynamic Programming Solver for Binh Xap Sam
 * This service finds the optimal 3-5-5 arrangement of 13 cards.
 */
import { Card, Arrangement } from '../types/chinesePoker';
import { HandEvaluator } from './HandEvaluator';
import { HandArrangementService } from './HandArrangement';

export class DP_Solver {
  private readonly handEvaluator: HandEvaluator;
  private readonly arrangementService: HandArrangementService;
  private memo: Map<string, Arrangement> = new Map();

  constructor() {
    this.handEvaluator = new HandEvaluator();
    this.arrangementService = new HandArrangementService();
  }

  /**
   * Finds the optimal arrangement of 13 cards using dynamic programming.
   * @param cards - The 13 cards to arrange.
   * @returns The optimal arrangement.
   */
  public findOptimalArrangement(cards: Card[]): Arrangement {
    const sortedCards = this.sortCards(cards);
    const key = this.getCacheKey(sortedCards);

    if (this.memo.has(key)) {
      return this.memo.get(key)!;
    }

    const arrangements = this.arrangementService.generateValidArrangements(sortedCards);
    let bestArrangement = arrangements[0];
    let bestScore = this.getArrangementScore(bestArrangement);

    for (let i = 1; i < arrangements.length; i++) {
      const currentScore = this.getArrangementScore(arrangements[i]);
      if (currentScore > bestScore) {
        bestScore = currentScore;
        bestArrangement = arrangements[i];
      }
    }

    this.memo.set(key, bestArrangement);
    return bestArrangement;
  }

  private getArrangementScore(arrangement: Arrangement): number {
    // A simple scoring heuristic: sum of hand ranks.
    // This can be replaced with a more sophisticated EV calculation.
    return (
      this.handEvaluator.getHandRank(arrangement.back.hand) * 100 +
      this.handEvaluator.getHandRank(arrangement.middle.hand) * 10 +
      this.handEvaluator.getHandRank(arrangement.front.hand)
    );
  }

  private sortCards(cards: Card[]): Card[] {
    return cards.sort((a, b) => {
      const rankA = this.handEvaluator.getRankValue(a.rank);
      const rankB = this.handEvaluator.getRankValue(b.rank);
      if (rankA !== rankB) {
        return rankA - rankB;
      }
      return a.suit.localeCompare(b.suit);
    });
  }

  private getCacheKey(cards: Card[]): string {
    return cards.map(c => `${c.rank}${c.suit}`).join(',');
  }
}
