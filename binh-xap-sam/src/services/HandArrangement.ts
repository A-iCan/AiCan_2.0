/**
 * Hand Arrangement Service
 * Generates all valid 3-5-5 arrangements for a 13-card hand.
 */
import { Card, Arrangement } from '../types/chinesePoker';
import { HandEvaluator } from './HandEvaluator';
import { FoulHandValidator } from './FoulHandValidator';
import { combinations } from '../lib/utils';

export class HandArrangementService {
  private readonly handEvaluator: HandEvaluator;
  private readonly foulHandValidator: FoulHandValidator;

  constructor() {
    this.handEvaluator = new HandEvaluator();
    this.foulHandValidator = new FoulHandValidator(this.handEvaluator);
  }

  /**
   * Generates all valid 3-5-5 arrangements.
   * @param cards - The 13 cards to arrange.
   * @returns An array of valid arrangements.
   */
  public generateValidArrangements(cards: Card[]): Arrangement[] {
    const arrangements: Arrangement[] = [];
    const frontCombinations = combinations(cards, 3);

    for (const frontCards of frontCombinations) {
      const remainingCards = cards.filter(c => !frontCards.includes(c));
      const middleCombinations = combinations(remainingCards, 5);

      for (const middleCards of middleCombinations) {
        const backCards = remainingCards.filter(c => !middleCards.includes(c));

        const arrangement: Arrangement = {
          front: { cards: frontCards, hand: this.handEvaluator.evaluate(frontCards) },
          middle: { cards: middleCards, hand: this.handEvaluator.evaluate(middleCards) },
          back: { cards: backCards, hand: this.handEvaluator.evaluate(backCards) },
        };

        if (!this.foulHandValidator.isFoul(arrangement)) {
          arrangements.push(arrangement);
        }
      }
    }
    return arrangements;
  }
}
