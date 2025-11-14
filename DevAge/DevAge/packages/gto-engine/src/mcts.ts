/**
 * V6 GTO-Ops: Monte Carlo Tree Search (MCTS) Core
 * 
 * Implements MCTS algorithm for Binh Xap Xam game tree exploration.
 * Uses UCB1 selection, simulation, and backpropagation to find optimal
 * arrangements.
 * 
 * Algorithm: UCT (Upper Confidence Bound applied to Trees)
 * - Selection: UCB1 formula
 * - Expansion: Add new nodes
 * - Simulation: Playout to terminal state
 * - Backpropagation: Update statistics
 */

import { Arrangement, Card, Rules } from '@bxz/engine/types';
import { HeadlessSimulator, SimulatorState } from './simulator';
import { enumerateArrangements } from '@bxz/engine/enumerate';

export interface MCTSNode {
  arrangement: Arrangement;
  visits: number;
  wins: number;
  totalValue: number;
  children: MCTSNode[];
  parent: MCTSNode | null;
  untriedActions: Arrangement[];
}

export interface MCTSConfig {
  iterations: number;
  explorationConstant: number; // C in UCB1 formula (typically sqrt(2))
  maxDepth: number;
}

/**
 * Monte Carlo Tree Search for Binh Xap Xam
 */
export class MCTSSolver {
  private simulator: HeadlessSimulator;
  private config: MCTSConfig;

  constructor(
    simulator: HeadlessSimulator,
    config: Partial<MCTSConfig> = {}
  ) {
    this.simulator = simulator;
    this.config = {
      iterations: config.iterations ?? 1000,
      explorationConstant: config.explorationConstant ?? Math.sqrt(2),
      maxDepth: config.maxDepth ?? 10,
    };
  }

  /**
   * Find optimal arrangement using MCTS
   * 
   * @param myCards - My 13 cards
   * @param opponentCards - Opponent's 13 cards (known or sampled)
   * @param rules - Game rules
   * @param all52 - Full deck
   * @returns Best arrangement found
   */
  solve(
    myCards: Card[],
    opponentCards: Card[],
    rules: Rules,
    all52: Card[]
  ): Arrangement {
    // Generate all possible arrangements
    const candidates = enumerateArrangements(myCards, {
      backTopK: 50,
      middleTopK: 50,
    });

    if (candidates.length === 0) {
      throw new Error('No valid arrangements');
    }

    if (candidates.length === 1) {
      return candidates[0]!;
    }

    // Create root node
    const root: MCTSNode = {
      arrangement: candidates[0]!,
      visits: 0,
      wins: 0,
      totalValue: 0,
      children: [],
      parent: null,
      untriedActions: candidates.slice(1),
    };

    // Run MCTS iterations
    for (let i = 0; i < this.config.iterations; i++) {
      const node = this.select(root);
      const expandedNode = this.expand(node);
      const value = this.simulate(expandedNode, opponentCards, rules, all52);
      this.backpropagate(expandedNode, value);
    }

    // Return best child (most visits)
    return this.getBestChild(root).arrangement;
  }

  /**
   * Selection phase: UCB1 selection
   */
  private select(node: MCTSNode): MCTSNode {
    while (node.children.length > 0 && node.untriedActions.length === 0) {
      node = this.getBestChild(node);
    }
    return node;
  }

  /**
   * Expansion phase: Add new child node
   */
  private expand(node: MCTSNode): MCTSNode {
    if (node.untriedActions.length > 0) {
      const action = node.untriedActions.pop()!;
      const child: MCTSNode = {
        arrangement: action,
        visits: 0,
        wins: 0,
        totalValue: 0,
        children: [],
        parent: node,
        untriedActions: [],
      };
      node.children.push(child);
      return child;
    }
    return node;
  }

  /**
   * Simulation phase: Playout to terminal state
   */
  private simulate(
    node: MCTSNode,
    opponentCards: Card[],
    rules: Rules,
    all52: Card[]
  ): number {
    const state: SimulatorState = {
      myArrangement: node.arrangement,
      opponentCards,
      rules,
      all52,
    };

    const result = this.simulator.simulate(state);
    return result.myScore;
  }

  /**
   * Backpropagation phase: Update statistics
   */
  private backpropagate(node: MCTSNode, value: number): void {
    let current: MCTSNode | null = node;
    while (current !== null) {
      current.visits++;
      current.totalValue += value;
      if (value > 0) {
        current.wins++;
      }
      current = current.parent;
    }
  }

  /**
   * Get best child using UCB1 formula
   */
  private getBestChild(node: MCTSNode): MCTSNode {
    if (node.children.length === 0) {
      return node;
    }

    const logN = Math.log(node.visits || 1);
    let bestChild = node.children[0]!;
    let bestValue = -Infinity;

    for (const child of node.children) {
      const exploitation = child.visits > 0 
        ? child.totalValue / child.visits 
        : 0;
      const exploration = this.config.explorationConstant * 
        Math.sqrt(logN / (child.visits || 1));
      const ucb1 = exploitation + exploration;

      if (ucb1 > bestValue) {
        bestValue = ucb1;
        bestChild = child;
      }
    }

    return bestChild;
  }
}

