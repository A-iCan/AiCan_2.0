/**
 * Phase 6A Optimal Arrangement Optimizer
 * 
 * Main service that combines:
 * - EV-based optimization (replaces greedy algorithm)
 * - GTO heuristics
 * - Statistical probability calculations
 * - Foul avoidance primacy
 */

import { Card, Arrangement } from '../types/chinesePoker';
import { OptimalDPSolver, EVResult, EVConfig } from './optimalDPSolver';
import { GTOHeuristics, GTORecommendation } from './gtoHeuristics';
import { StatisticalProbabilityCalculator } from './statisticalProbability';
import { OpponentDetectionSystem, CounterStrategy } from './opponentDetection';
import { KellyCriterionBetSizing, BankrollConfig } from './kellyCriterion';

export interface OptimizationResult {
  arrangement: Arrangement;
  ev: number;
  scoopProbability: number;
  foulProbability: number;
  shouldSurrender: boolean;
  surrenderReason?: string;
  confidence: number;
  method: 'gto-heuristic' | 'ev-optimization' | 'hybrid' | 'opponent-counter';
  stats: {
    suitDistribution: any[];
    pairFrequencies: any[];
    handStrengthPercentile: number;
  };
  opponentCounterStrategy?: CounterStrategy;
  kellyBetSize?: {
    fraction: number;
    absoluteBet: number;
    edge: number;
    shouldBet: boolean;
  };
}

export class ArrangementOptimizer {
  private dpSolver: OptimalDPSolver;
  private gtoHeuristics: GTOHeuristics;
  private statsCalculator: StatisticalProbabilityCalculator;
  private opponentDetection: OpponentDetectionSystem;
  private kellyCriterion: KellyCriterionBetSizing;

  constructor() {
    this.dpSolver = new OptimalDPSolver();
    this.gtoHeuristics = new GTOHeuristics();
    this.statsCalculator = new StatisticalProbabilityCalculator();
    this.opponentDetection = new OpponentDetectionSystem();
    this.kellyCriterion = new KellyCriterionBetSizing();
  }

  /**
   * Optimize arrangement using Phase 6A optimal DP solver
   * Now includes Phase 6B (opponent detection) and Phase 6C (Kelly Criterion)
   */
  async optimize(
    cards: Card[],
    config: EVConfig = {},
    opponentIds?: string[], // Phase 6B: Opponent IDs for counter-strategies
    bankrollConfig?: BankrollConfig // Phase 6C: Bankroll config for Kelly Criterion
  ): Promise<OptimizationResult> {
    if (cards.length !== 13) {
      throw new Error('Must provide exactly 13 cards');
    }

    // Calculate statistical probabilities
    const suitDistribution = this.statsCalculator.calculateSuitDistribution(cards);
    const pairFrequencies = this.statsCalculator.calculatePairFrequencies(cards);

    // Try GTO heuristics first (faster)
    const gtoArrangement = this.gtoHeuristics.applyFivePairRule(cards);
    
    let bestResult: EVResult;
    let method: 'gto-heuristic' | 'ev-optimization' | 'hybrid';

    if (gtoArrangement) {
      // Use GTO heuristic for 5-pair hands
      const gtoEV = await this.dpSolver.calculateEV(gtoArrangement, config, cards);
      
      // Also try EV optimization to compare
      const evOptimized = await this.dpSolver.findOptimalArrangement(cards, {
        ...config,
        numSimulations: (config.numSimulations || 10000) / 2, // Use half for comparison
      });

      // Choose best result
      if (gtoEV.ev >= evOptimized.ev) {
        bestResult = gtoEV;
        method = 'gto-heuristic';
      } else {
        bestResult = evOptimized;
        method = 'hybrid';
      }
    } else {
      // Use EV optimization for non-5-pair hands
      bestResult = await this.dpSolver.findOptimalArrangement(cards, config);
      method = 'ev-optimization';
    }

    // Check surrender threshold
    const shouldSurrender = this.gtoHeuristics.shouldSurrender(
      bestResult.arrangement,
      bestResult.scoopProbability
    );

    // Calculate hand strength percentile
    const frontStats = this.statsCalculator.calculateHandStrengthStats(bestResult.arrangement.front);
    const middleStats = this.statsCalculator.calculateHandStrengthStats(bestResult.arrangement.middle);
    const backStats = this.statsCalculator.calculateHandStrengthStats(bestResult.arrangement.back);
    const avgPercentile = (frontStats.percentile + middleStats.percentile + backStats.percentile) / 3;

    // Enforce foul avoidance primacy
    if (this.isFoul(bestResult.arrangement)) {
      // If arrangement is a foul, try to find a non-foul alternative
      const nonFoulResult = await this.findNonFoulArrangement(cards, config);
      if (nonFoulResult) {
        bestResult = nonFoulResult;
      } else {
        // If no non-foul arrangement exists, recommend surrender
        return {
          ...bestResult,
          shouldSurrender: true,
          surrenderReason: 'No valid non-foul arrangement found',
          method,
          stats: {
            suitDistribution,
            pairFrequencies,
            handStrengthPercentile: avgPercentile,
          },
        };
      }
    }

    // Phase 6B: Check for opponent counter-strategies
    let opponentCounterStrategy: CounterStrategy | undefined;
    if (opponentIds && opponentIds.length > 0) {
      // Try to get counter-strategy for primary opponent
      const primaryOpponent = opponentIds[0];
      const counterStrategy = this.opponentDetection.getCounterStrategy(primaryOpponent, cards);
      if (counterStrategy && counterStrategy.expectedEVImprovement > 0.3) {
        // Use counter-strategy if it improves EV by >0.3
        opponentCounterStrategy = counterStrategy;
        method = 'opponent-counter';
        // TODO: Actually apply counter-strategy to arrangement
      }
    }

    // Phase 6C: Calculate Kelly Criterion bet size
    let kellyBetSize: OptimizationResult['kellyBetSize'] | undefined;
    if (bankrollConfig) {
      const betSize = this.kellyCriterion.calculateBetSize(
        {
          arrangement: bestResult.arrangement,
          ev: bestResult.ev,
          scoopProbability: bestResult.scoopProbability,
          foulProbability: bestResult.foulProbability,
          shouldSurrender,
          confidence: bestResult.confidence,
          method,
          stats: {
            suitDistribution,
            pairFrequencies,
            handStrengthPercentile: avgPercentile,
          },
        },
        bankrollConfig
      );
      
      const shouldBet = this.kellyCriterion.shouldBet({
        arrangement: bestResult.arrangement,
        ev: bestResult.ev,
        scoopProbability: bestResult.scoopProbability,
        foulProbability: bestResult.foulProbability,
        shouldSurrender,
        confidence: bestResult.confidence,
        method,
        stats: {
          suitDistribution,
          pairFrequencies,
          handStrengthPercentile: avgPercentile,
        },
      });

      kellyBetSize = {
        fraction: betSize.fraction,
        absoluteBet: betSize.absoluteBet,
        edge: betSize.edge,
        shouldBet,
      };
    }

    return {
      arrangement: bestResult.arrangement,
      ev: bestResult.ev,
      scoopProbability: bestResult.scoopProbability,
      foulProbability: bestResult.foulProbability,
      shouldSurrender,
      surrenderReason: shouldSurrender ? 'Hand strength below surrender threshold' : undefined,
      confidence: bestResult.confidence,
      method,
      stats: {
        suitDistribution,
        pairFrequencies,
        handStrengthPercentile: avgPercentile,
      },
      opponentCounterStrategy,
      kellyBetSize,
    };
  }

  /**
   * Check if arrangement is a foul
   */
  private isFoul(arrangement: Arrangement): boolean {
    const frontStrength = this.calculateHandStrength(arrangement.front);
    const middleStrength = this.calculateHandStrength(arrangement.middle);
    const backStrength = this.calculateHandStrength(arrangement.back);

    return !(backStrength >= middleStrength && middleStrength >= frontStrength);
  }

  /**
   * Calculate hand strength
   */
  private calculateHandStrength(hand: { cards: Card[] }): number {
    const stats = this.statsCalculator.calculateHandStrengthStats(hand);
    return stats.percentile * 100;
  }

  /**
   * Find a non-foul arrangement
   */
  private async findNonFoulArrangement(
    cards: Card[],
    config: EVConfig
  ): Promise<EVResult | null> {
    // Generate arrangements and find first non-foul one with reasonable EV
    const arrangements = this.generateAllArrangements(cards);
    
    for (const arrangement of arrangements.slice(0, 100)) { // Limit search
      if (!this.isFoul(arrangement)) {
        const evResult = await this.dpSolver.calculateEV(arrangement, {
          ...config,
          numSimulations: (config.numSimulations || 10000) / 10, // Quick check
        }, cards); // CRITICAL FIX: Pass player cards
        if (evResult.ev > -10) { // Reasonable EV threshold
          return evResult;
        }
      }
    }

    return null;
  }

  /**
   * Generate all valid arrangements
   */
  private generateAllArrangements(cards: Card[]): Arrangement[] {
    const arrangements: Arrangement[] = [];
    
    // Generate all combinations of 3 cards for front
    const frontCombos = this.combinations(cards, 3);
    
    for (const frontCards of frontCombos.slice(0, 50)) { // Limit for performance
      const remainingCards = cards.filter(c => 
        !frontCards.some(fc => fc.suit === c.suit && fc.rank === c.rank)
      );
      
      // Generate all combinations of 5 cards for middle
      const middleCombos = this.combinations(remainingCards, 5);
      
      for (const middleCards of middleCombos.slice(0, 20)) { // Limit for performance
        const backCards = remainingCards.filter(c => 
          !middleCards.some(mc => mc.suit === c.suit && mc.rank === c.rank)
        );
        
        arrangements.push({
          front: { cards: frontCards },
          middle: { cards: middleCards },
          back: { cards: backCards },
        });
      }
    }
    
    return arrangements;
  }

  /**
   * Generate combinations (n choose k)
   */
  private combinations<T>(array: T[], k: number): T[][] {
    if (k === 0) return [[]];
    if (k > array.length) return [];
    
    const result: T[][] = [];
    
    for (let i = 0; i <= array.length - k; i++) {
      const head = array[i];
      const tail = array.slice(i + 1);
      const tailCombos = this.combinations(tail, k - 1);
      
      for (const combo of tailCombos) {
        result.push([head, ...combo]);
      }
    }
    
    return result;
  }
}

