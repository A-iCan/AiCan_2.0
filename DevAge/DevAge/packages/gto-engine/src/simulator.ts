/**
 * V6 GTO-Ops: Headless Simulator
 * 
 * Provides a headless game simulator for Binh Xap Xam that can run
 * thousands of simulations without UI overhead. Used by MCTS and CFR
 * algorithms for game tree exploration.
 * 
 * Features:
 * - Fast, deterministic simulation
 * - State management without UI
 * - Opponent modeling integration
 * - Statistical tracking
 */

import { Arrangement, Card, Rules } from '@bxz/engine/types';
import { scoreHeadsUp } from '@bxz/engine/score';
import { enumerateArrangements } from '@bxz/engine/enumerate';

export interface SimulatorState {
  myArrangement: Arrangement;
  opponentCards: Card[];
  rules: Rules;
  all52: Card[];
}

export interface SimulationResult {
  myScore: number;
  opponentScore: number;
  outcome: 'win' | 'loss' | 'tie';
  scoop: boolean;
}

/**
 * Headless simulator for Binh Xap Xam
 * 
 * Simulates a single game outcome given:
 * - My arrangement (fixed)
 * - Opponent's 13 cards
 * - Game rules
 * 
 * The simulator assumes opponent plays optimally (GTO assumption).
 */
export class HeadlessSimulator {
  /**
   * Simulate a single game
   * 
   * @param state - Game state (my arrangement, opponent cards, rules)
   * @param opponentModel - Optional opponent model for non-GTO play
   * @returns Simulation result
   */
  simulate(
    state: SimulatorState,
    opponentModel?: (cards: Card[], myArrangement: Arrangement) => Arrangement
  ): SimulationResult {
    const { myArrangement, opponentCards, rules, all52 } = state;

    // Get opponent's optimal arrangement
    let opponentArrangement: Arrangement;
    if (opponentModel) {
      opponentArrangement = opponentModel(opponentCards, myArrangement);
    } else {
      // GTO: Opponent maximizes their own score
      const candidates = enumerateArrangements(opponentCards, {
        backTopK: 50,
        middleTopK: 50,
      });
      
      if (candidates.length === 0) {
        throw new Error('No valid arrangements for opponent');
      }

      let best = candidates[0]!;
      let bestScore = -1e9;
      
      for (const candidate of candidates) {
        const score = scoreHeadsUp(candidate, myArrangement, rules).total;
        if (score > bestScore) {
          bestScore = score;
          best = candidate;
        }
      }
      
      opponentArrangement = best;
    }

    // Score the game
    const myResult = scoreHeadsUp(myArrangement, opponentArrangement, rules);
    const opponentResult = scoreHeadsUp(opponentArrangement, myArrangement, rules);

    return {
      myScore: myResult.total,
      opponentScore: opponentResult.total,
      outcome: myResult.total > opponentResult.total ? 'win' 
        : myResult.total < opponentResult.total ? 'loss' 
        : 'tie',
      scoop: myResult.scoop === 1,
    };
  }

  /**
   * Run batch simulations
   * 
   * @param state - Base game state
   * @param opponentSamples - Array of opponent card samples
   * @param opponentModel - Optional opponent model
   * @returns Array of simulation results
   */
  simulateBatch(
    state: SimulatorState,
    opponentSamples: Card[][],
    opponentModel?: (cards: Card[], myArrangement: Arrangement) => Arrangement
  ): SimulationResult[] {
    return opponentSamples.map(sample => {
      return this.simulate(
        { ...state, opponentCards: sample },
        opponentModel
      );
    });
  }

  /**
   * Calculate win rate from simulation results
   */
  calculateWinRate(results: SimulationResult[]): number {
    if (results.length === 0) return 0;
    const wins = results.filter(r => r.outcome === 'win').length;
    return wins / results.length;
  }

  /**
   * Calculate expected value from simulation results
   */
  calculateEV(results: SimulationResult[]): number {
    if (results.length === 0) return 0;
    const sum = results.reduce((acc, r) => acc + r.myScore, 0);
    return sum / results.length;
  }
}

