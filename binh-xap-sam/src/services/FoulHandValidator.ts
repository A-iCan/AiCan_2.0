/**
 * Foul Hand Validator Service - SOLID Principles Refactor
 * 
 * Single Responsibility: Validate if an arrangement violates foul rules.
 * Rule: Back >= Middle >= Front (Back must be strongest, Front weakest)
 * 
 * @module services/FoulHandValidator
 */

import { Arrangement } from '../types/chinesePoker';
import { IEvaluator } from './HandEvaluator';

/**
 * Foul Hand Validator
 * 
 * Single Responsibility Principle: Only responsible for foul validation logic
 */
export class FoulHandValidator {
  constructor(private readonly evaluator: IEvaluator) {}

  /**
   * Check if arrangement is a foul (Back < Middle < Front)
   * 
   * A foul occurs when the arrangement violates the rule:
   * Back >= Middle >= Front
   * 
   * @param arrangement The arrangement to validate
   * @returns true if arrangement is a foul, false otherwise
   */
  isFoul(arrangement: Arrangement): boolean {
    const frontStrength = this.evaluator.calculateHandStrength(arrangement.front);
    const middleStrength = this.evaluator.calculateHandStrength(arrangement.middle);
    const backStrength = this.evaluator.calculateHandStrength(arrangement.back);

    // Foul if Back < Middle OR Middle < Front
    return !(backStrength >= middleStrength && middleStrength >= frontStrength);
  }

  /**
   * Validate arrangement and return detailed foul information
   * 
   * @param arrangement The arrangement to validate
   * @returns Object containing foul status and violation details
   */
  validateArrangement(arrangement: Arrangement): {
    isFoul: boolean;
    violations: string[];
    strengths: {
      front: number;
      middle: number;
      back: number;
    };
  } {
    const frontStrength = this.evaluator.calculateHandStrength(arrangement.front);
    const middleStrength = this.evaluator.calculateHandStrength(arrangement.middle);
    const backStrength = this.evaluator.calculateHandStrength(arrangement.back);

    const violations: string[] = [];
    
    if (backStrength < middleStrength) {
      violations.push('Back hand is weaker than Middle hand');
    }
    
    if (middleStrength < frontStrength) {
      violations.push('Middle hand is weaker than Front hand');
    }

    return {
      isFoul: violations.length > 0,
      violations,
      strengths: {
        front: frontStrength,
        middle: middleStrength,
        back: backStrength,
      },
    };
  }
}

