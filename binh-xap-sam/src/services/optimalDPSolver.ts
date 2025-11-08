/**
 * Phase 6A Optimal Dynamic Programming Solver for Binh Xap Sam
 * 
 * Replaces greedy algorithm with EV-based global optimization.
 * Implements Monte Carlo simulation for EV estimation.
 * 
 * SOLID Principles Refactor (KIO-TASK-02):
 * - Single Responsibility: Orchestrates EV calculation and optimization
 * - Dependency Inversion: Depends on service abstractions
 * - Open/Closed: Extensible via service injection
 * 
 * Goal: Improve BSX ROI from -87.42% to -65% (22pp improvement)
 * 
 * @module services/optimalDPSolver
 */

import { Card, Arrangement } from '../types/chinesePoker';
import { HandEvaluator, IEvaluator } from './HandEvaluator';
import { FoulHandValidator } from './FoulHandValidator';
import { GTOHeuristics } from './GTOHeuristics';
import { HandPermutationService } from './HandPermutationService';
import { OpponentProfileService } from './OpponentProfileService';
import { GAME_CONSTANTS, DEFAULT_SIMULATION_CONFIG } from './GameConstants';

/**
 * Expected Value calculation result
 */
export interface EVResult {
  ev: number;
  arrangement: Arrangement;
  scoopProbability: number;
  foulProbability: number;
  confidence: number; // 0-1, based on simulation sample size
  shouldSurrender: boolean;
}

/**
 * Configuration for EV calculation
 */
export interface EVConfig {
  numSimulations?: number; // Monte Carlo simulations (default: 10000)
  opponentCount?: number; // Number of opponents (default: 3 for 4-player)
  timeBudgetMs?: number; // Max time for calculation (default: 2000ms)
}

/**
 * Optimal DP Solver - EV-based global optimization
 * 
 * SOLID Refactor: Orchestrates specialized services via dependency injection
 */
export class OptimalDPSolver {
  private readonly defaultSimulations = DEFAULT_SIMULATION_CONFIG.NUM_SIMULATIONS;
  private readonly defaultOpponentCount = DEFAULT_SIMULATION_CONFIG.OPPONENT_COUNT;
  private readonly defaultTimeBudgetMs = DEFAULT_SIMULATION_CONFIG.TIME_BUDGET_MS;

  private readonly evaluator: IEvaluator;
  private readonly foulValidator: FoulHandValidator;
  private readonly gtoHeuristics: GTOHeuristics;
  private readonly permutationService: HandPermutationService;
  private readonly opponentService: OpponentProfileService;

  /**
   * Constructor with dependency injection
   * 
   * @param evaluator Hand evaluator service (defaults to HandEvaluator)
   * @param foulValidator Foul validator service
   * @param permutationService Permutation service
   * @param opponentService Opponent simulation service
   */
  constructor(
    evaluator?: IEvaluator,
    foulValidator?: FoulHandValidator,
    permutationService?: HandPermutationService,
    opponentService?: OpponentProfileService,
    gtoHeuristics?: GTOHeuristics
  ) {
    // Dependency Inversion: Use provided services or create defaults
    this.evaluator = evaluator || new HandEvaluator();
    this.foulValidator = foulValidator || new FoulHandValidator(this.evaluator);
    this.permutationService = permutationService || new HandPermutationService(this.evaluator);
    this.opponentService = opponentService || new OpponentProfileService(this.evaluator);
    this.gtoHeuristics = gtoHeuristics || new GTOHeuristics(this.evaluator);
  }

  /**
   * Calculate EV for a given arrangement
   * Uses Monte Carlo simulation with 1-6 scoring system
   */
  async calculateEV(
    arrangement: Arrangement,
    config: EVConfig = {},
    playerCards?: Card[] // Track player cards to exclude from opponent simulation
  ): Promise<EVResult> {
    const {
      numSimulations = this.defaultSimulations,
      opponentCount = this.defaultOpponentCount,
      timeBudgetMs = this.defaultTimeBudgetMs,
    } = config;

    // Extract player cards from arrangement if not provided
    const usedCards = playerCards || [
      ...arrangement.front.cards,
      ...arrangement.middle.cards,
      ...arrangement.back.cards,
    ];

    const startTime = Date.now();
    let simulations = 0;
    let totalEV = 0;
    let scoopCount = 0;
    let foulCount = 0;

    // Monte Carlo simulation
    while (simulations < numSimulations && Date.now() - startTime < timeBudgetMs) {
      const result = this.simulateGame(arrangement, opponentCount, usedCards);
      totalEV += result.ev;
      if (result.scoop) scoopCount++;
      if (result.foul) foulCount++;
      simulations++;
    }

    const avgEV = totalEV / simulations;
    const scoopProbability = scoopCount / simulations;
    const foulProbability = foulCount / simulations;
    const confidence = Math.min(1, simulations / numSimulations);
    const shouldSurrender = scoopProbability >= 0.4;

    return {
      ev: avgEV,
      arrangement,
      scoopProbability,
      foulProbability,
      confidence,
      shouldSurrender,
    };
  }

  /**
   * Simulate a single game outcome
   * 
   * Delegates to specialized services (SOLID: Single Responsibility)
   */
  private simulateGame(
    arrangement: Arrangement,
    opponentCount: number,
    playerCards: Card[] // Exclude player cards from opponent deck
  ): {
    ev: number;
    scoop: boolean;
    foul: boolean;
  } {
    // Check for foul (catastrophic penalty) - delegated to FoulHandValidator
    if (this.foulValidator.isFoul(arrangement)) {
      return {
        ev: GAME_CONSTANTS.FOUL_PENALTY,
        scoop: false,
        foul: true,
      };
    }

    // Generate random opponent arrangements - delegated to OpponentProfileService
    const opponentArrangements = this.opponentService.generateRandomOpponentArrangements(
      opponentCount,
      playerCards
    );

    // Calculate scores vs each opponent - delegated to OpponentProfileService
    let totalScore = 0;
    let wins = 0;

    for (const opponent of opponentArrangements) {
      const score = this.opponentService.compareArrangements(arrangement, opponent);
      totalScore += score;
      if (score === 6) wins++;
    }

    const scoop = wins === opponentCount;
    const ev = totalScore / opponentCount; // Average EV per opponent

    return { ev, scoop, foul: false };
  }


  /**
   * Find optimal arrangement using DP with EV optimization
   * 
   * Orchestrates services to find the best arrangement (SOLID: Single Responsibility)
   */
  async findOptimalArrangement(
    cards: Card[],
    config: EVConfig = {}
  ): Promise<EVResult> {
    // Guard: Prevent undefined .length crash (P0 fix)
    if (!cards || !Array.isArray(cards)) {
      throw new Error(`Invalid cards input: expected array, received ${typeof cards}`);
    }
    
    if (cards.length !== GAME_CONSTANTS.CARDS_PER_PLAYER) {
      throw new Error(`Must provide exactly ${GAME_CONSTANTS.CARDS_PER_PLAYER} cards`);
    }

    // Attempt to apply GTO heuristics for a fast path
    const heuristicArrangement = this.gtoHeuristics.apply(cards);
    if (heuristicArrangement) {
      return this.calculateEV(heuristicArrangement, config, cards);
    }

    // Generate all valid arrangements - delegated to HandPermutationService
    let arrangements = this.permutationService.generateAllArrangements(cards);

    // Foul Avoidance Primacy: Filter out any foul arrangements immediately
    arrangements = arrangements.filter(arr => !this.foulValidator.isFoul(arr));

    // Guard clause: Ensure arrangements were generated (safe null/undefined check)
    if (!arrangements || !Array.isArray(arrangements)) {
      throw new Error(`Permutation service returned invalid result: ${typeof arrangements}`);
    }

    if (arrangements.length === 0) {
      throw new Error('Failed to generate any valid arrangements');
    }
    
    // Calculate EV for each arrangement
    const evResults: EVResult[] = [];
    const startTime = Date.now();
    const { timeBudgetMs = this.defaultTimeBudgetMs } = config;

    for (const arrangement of arrangements) {
      if (Date.now() - startTime >= timeBudgetMs) break;
      
      const evResult = await this.calculateEV(arrangement, {
        ...config,
        numSimulations: Math.floor((config.numSimulations || this.defaultSimulations) / arrangements.length),
      }, cards); // Pass player cards to exclude from simulation
      evResults.push(evResult);
    }

    // Return arrangement with highest EV
    if (evResults.length === 0) {
      throw new Error('Failed to calculate EV for any arrangements');
    }
    evResults.sort((a, b) => b.ev - a.ev);
    return evResults[0];
  }
}

