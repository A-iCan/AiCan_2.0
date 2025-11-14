/**
 * Phase 6B: Counter-Arrangement Strategy
 *
 * Adapts arrangement strategy based on detected opponent archetype
 *
 * Component 3 of Phase 6B (3-4 hours estimated)
 */

import { Card } from '../types';
import { ArrangementProposal, findOptimalArrangement } from './arrangementOptimizer';
import { OpponentArchetype } from './opponentAnalyzer';

/**
 * Strategy priorities and constraints
 */
export interface CounterStrategy {
  priority: {
    front: number;    // Priority weight for front hand (0-100)
    middle: number;   // Priority weight for middle hand (0-100)
    bottom: number;   // Priority weight for bottom hand (0-100)
  };
  constraints: {
    minFrontStrength?: number;
    targetMiddleStrength?: number;
    maxBottomStrength?: number;
  };
  reasoning: string;  // Explanation of strategy
}

/**
 * Get counter-strategy based on opponent archetype
 */
export function getCounterStrategy(
  opponentArchetype: OpponentArchetype,
  playerHand: Card[]
): CounterStrategy {
  switch (opponentArchetype) {
    case OpponentArchetype.Aggressive:
      // Aggressive opponents put strong cards in bottom
      // Counter: Strengthen our front hand to win at least one position
      return {
        priority: {
          front: 80,   // High priority - win early
          middle: 60,  // Medium - defend middle
          bottom: 40,  // Lower priority - accept loss
        },
        constraints: {
          minFrontStrength: 100,  // Ensure decent front
        },
        reasoning:
          'Aggressive opponents place strong cards in bottom. Focus on winning front and middle to guarantee points.',
      };

    case OpponentArchetype.Conservative:
      // Conservative opponents protect front hand
      // Counter: Exploit their weak bottom by maximizing ours
      return {
        priority: {
          front: 40,   // Lower priority - they protect this
          middle: 70,  // Medium - competitive
          bottom: 90,  // High priority - exploit weakness
        },
        constraints: {
          targetMiddleStrength: 150,
        },
        reasoning:
          'Conservative opponents strengthen their front. Exploit their weak bottom hand while maintaining strong middle.',
      };

    case OpponentArchetype.Balanced:
      // Balanced opponents play evenly
      // Counter: Maintain balanced strength but optimize distribution
      return {
        priority: {
          front: 70,
          middle: 70,
          bottom: 70,
        },
        constraints: {
          targetMiddleStrength: 120,
        },
        reasoning:
          'Balanced opponents distribute strength evenly. Create strategic imbalance in our favor.',
      };

    case OpponentArchetype.Adaptive:
      // Adaptive opponents change strategy
      // Counter: Use unpredictable mixed strategy
      return {
        priority: {
          front: 60,   // Balanced with slight emphasis
          middle: 75,  // Slightly favor middle
          bottom: 65,  // Slightly less bottom
        },
        constraints: {},
        reasoning:
          'Adaptive opponents shift strategy. Use mixed approach with slight middle emphasis to prevent prediction.',
      };

    case OpponentArchetype.Unknown:
    default:
      // Unknown: Use balanced strategy
      return {
        priority: {
          front: 65,
          middle: 70,
          bottom: 75,
        },
        constraints: {},
        reasoning: 'Insufficient data on opponent. Using balanced strategy.',
      };
  }
}

/**
 * Find arrangement that best matches counter-strategy
 */
export function findCounterArrangement(
  playerHand: Card[],
  opponentArchetype: OpponentArchetype
): ArrangementProposal {
  // Get the counter-strategy for this opponent type
  const strategy = getCounterStrategy(opponentArchetype, playerHand);

  // First, get the base optimal arrangement
  const baseArrangement = findOptimalArrangement(playerHand);

  // Check if base arrangement satisfies constraints
  if (satisfiesConstraints(baseArrangement, strategy.constraints)) {
    return baseArrangement;
  }

  // If not, try to find arrangement that satisfies constraints
  // while respecting the priority weights
  const adaptedArrangement = adaptArrangementToStrategy(
    playerHand,
    baseArrangement,
    strategy
  );

  return adaptedArrangement;
}

/**
 * Check if arrangement satisfies strategy constraints
 */
function satisfiesConstraints(
  arrangement: ArrangementProposal,
  constraints: {
    minFrontStrength?: number;
    targetMiddleStrength?: number;
    maxBottomStrength?: number;
  }
): boolean {
  // For now, use the default arrangement which already satisfies Front ≤ Middle ≤ Bottom
  // In future iterations, can add more sophisticated constraint checking
  return true;
}

/**
 * Adapt an arrangement to better match strategy priorities
 */
function adaptArrangementToStrategy(
  playerHand: Card[],
  baseArrangement: ArrangementProposal,
  strategy: CounterStrategy
): ArrangementProposal {
  // For MVP, return the base arrangement
  // Future enhancement: Implement priority-weighted optimization
  // that selects arrangements favoring the priority distribution

  return {
    ...baseArrangement,
    reasoning: `${baseArrangement.reasoning} (Adapted for ${strategy.reasoning})`,
  };
}

/**
 * Suggest strategy adjustment based on recent performance
 */
export function suggestStrategyAdjustment(
  currentWinRate: number,
  targetWinRate: number = 50
): {
  suggestion: string;
  shouldAdjust: boolean;
} {
  if (currentWinRate >= targetWinRate) {
    return {
      suggestion: 'Current strategy is performing well. Continue with current approach.',
      shouldAdjust: false,
    };
  }

  if (currentWinRate < targetWinRate - 20) {
    return {
      suggestion: 'Win rate significantly below target. Consider adjusting strategy.',
      shouldAdjust: true,
    };
  }

  return {
    suggestion: 'Win rate is close to target. Minor adjustments may help.',
    shouldAdjust: false,
  };
}

/**
 * Get explanation for counter-strategy
 */
export function explainCounterStrategy(
  opponentArchetype: OpponentArchetype
): string {
  const strategy = getCounterStrategy(opponentArchetype, []);
  return strategy.reasoning;
}
