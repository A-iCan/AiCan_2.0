/**
 * BSX REST API Layer
 *
 * TypeScript REST API that integrates with validated service layer
 * Provides endpoints for per-hand sync, opponent tracking, and learning
 *
 * Phase 2: Backend REST API Deployment
 */

import { playGame, GameResult } from '../services/gameSimulator';
import {
  recordOpponentGame,
  getProfile,
  classifyOpponent,
  OpponentArchetype
} from '../services/opponentAnalyzer';
import {
  updateLearningWeights,
  getLearningMetrics,
  getSuggestedAdjustment
} from '../services/learningSystem';
import { Card } from '../types';

/**
 * API Request/Response Models
 */

export interface ApiCard {
  rank: string;
  suit: string;
}

export interface RecordHandRequest {
  opponentId: string;
  opponentFront: ApiCard[];
  opponentMiddle: ApiCard[];
  opponentBottom: ApiCard[];
  playerFront: ApiCard[];
  playerMiddle: ApiCard[];
  playerBottom: ApiCard[];
}

export interface RecordHandResponse {
  success: boolean;
  opponentId: string;
  gameResult: {
    outcome: 'win' | 'loss' | 'tie';
    playerScore: number;
    opponentScore: number;
    scoreDelta: number;
  };
  opponentProfile: {
    totalGames: number;
    wins: number;
    losses: number;
    ties: number;
    winRate: number;
    archetype: string;
    archetypeConfidence: number;
  };
  strategy: {
    archetype: string;
    weights: {
      frontPriority: number;
      middlePriority: number;
      bottomPriority: number;
    };
    suggestion: string;
  };
}

export interface GetOpponentRequest {
  opponentId: string;
}

export interface GetOpponentResponse {
  opponentId: string;
  totalGames: number;
  wins: number;
  losses: number;
  ties: number;
  winRate: number;
  archetype: string;
  archetypeConfidence: number;
  statistics: {
    aggressionScore: number;
    frontHandAvgStrength: number;
    middleHandAvgStrength: number;
    bottomHandAvgStrength: number;
    strengthVariance: number;
  };
}

export interface GetStrategyRequest {
  archetype: string;
}

export interface GetStrategyResponse {
  archetype: string;
  gamesPlayed: number;
  winRate: number;
  weights: {
    frontPriority: number;
    middlePriority: number;
    bottomPriority: number;
  };
  suggestion: string;
  convergenceGames: number;
}

export interface PlaySimulationRequest {
  playerFront: ApiCard[];
  playerMiddle: ApiCard[];
  playerBottom: ApiCard[];
  numGames?: number;
}

export interface PlaySimulationResponse {
  totalGames: number;
  wins: number;
  losses: number;
  ties: number;
  winRate: number;
  averageScoreDelta: number;
  summary: string;
}

export interface HealthResponse {
  status: 'healthy' | 'degraded' | 'unhealthy';
  services: {
    gameSimulator: boolean;
    opponentAnalyzer: boolean;
    learningSystem: boolean;
  };
  timestamp: string;
  version: string;
}

/**
 * Helper: Convert API Card format to internal Card format
 */
function apiCardToInternal(apiCard: ApiCard): Card {
  return {
    rank: apiCard.rank as any,
    suit: apiCard.suit as any,
  };
}

/**
 * API Endpoint Implementations
 */

/**
 * POST /api/game/record-hand
 * Record a single hand result and update opponent profile
 */
export async function recordHand(request: RecordHandRequest): Promise<RecordHandResponse> {
  try {
    // Convert API cards to internal format
    const playerFront = request.playerFront.map(apiCardToInternal);
    const playerMiddle = request.playerMiddle.map(apiCardToInternal);
    const playerBottom = request.playerBottom.map(apiCardToInternal);
    const opponentFront = request.opponentFront.map(apiCardToInternal);
    const opponentMiddle = request.opponentMiddle.map(apiCardToInternal);
    const opponentBottom = request.opponentBottom.map(apiCardToInternal);

    // Play the game to get result
    const gameResult = playGame(playerFront, playerMiddle, playerBottom);

    // Record opponent game
    const opponentProfile = recordOpponentGame(
      request.opponentId,
      {
        front: opponentFront,
        middle: opponentMiddle,
        bottom: opponentBottom,
      },
      {
        ...gameResult,
        // Ensure we have the required fields
        outcome: gameResult.outcome,
        scoreDelta: gameResult.scoreDelta,
      }
    );

    // Classify opponent
    const classification = classifyOpponent(opponentProfile);

    // Update learning weights
    const didWin = gameResult.outcome === 'win';
    const archetypeEnum = classification.archetype as OpponentArchetype;
    updateLearningWeights(archetypeEnum, gameResult, didWin);

    // Get strategy for this archetype
    const strategyMetrics = getLearningMetrics(archetypeEnum);
    const adjustment = getSuggestedAdjustment(archetypeEnum);

    return {
      success: true,
      opponentId: request.opponentId,
      gameResult: {
        outcome: gameResult.outcome,
        playerScore: gameResult.playerScore,
        opponentScore: gameResult.opponentScore,
        scoreDelta: gameResult.scoreDelta,
      },
      opponentProfile: {
        totalGames: opponentProfile.totalGames,
        wins: opponentProfile.wins,
        losses: opponentProfile.losses,
        ties: opponentProfile.ties,
        winRate: opponentProfile.winRate,
        archetype: classification.archetype,
        archetypeConfidence: classification.confidence,
      },
      strategy: {
        archetype: archetypeEnum,
        weights: strategyMetrics.strategyWeights,
        suggestion: adjustment.suggestion,
      },
    };
  } catch (error) {
    throw new Error(`Failed to record hand: ${error}`);
  }
}

/**
 * GET /api/game/opponent/:opponentId
 * Get opponent profile and statistics
 */
export function getOpponentProfile(opponentId: string): GetOpponentResponse {
  try {
    const profile = getProfile(opponentId);

    if (!profile) {
      throw new Error(`Opponent ${opponentId} not found`);
    }

    const classification = classifyOpponent(profile);

    return {
      opponentId: profile.playerId,
      totalGames: profile.totalGames,
      wins: profile.wins,
      losses: profile.losses,
      ties: profile.ties,
      winRate: profile.winRate,
      archetype: classification.archetype,
      archetypeConfidence: classification.confidence,
      statistics: {
        aggressionScore: profile.statistics.aggressionScore,
        frontHandAvgStrength: profile.statistics.frontHandAvgStrength,
        middleHandAvgStrength: profile.statistics.middleHandAvgStrength,
        bottomHandAvgStrength: profile.statistics.bottomHandAvgStrength,
        strengthVariance: profile.statistics.strengthVariance,
      },
    };
  } catch (error) {
    throw new Error(`Failed to get opponent profile: ${error}`);
  }
}

/**
 * POST /api/game/strategy
 * Get strategy and recommendations for an opponent archetype
 */
export function getStrategy(request: GetStrategyRequest): GetStrategyResponse {
  try {
    // Convert string archetype to enum
    const archetypeEnum = (request.archetype as any) as OpponentArchetype;

    const metrics = getLearningMetrics(archetypeEnum);
    const adjustment = getSuggestedAdjustment(archetypeEnum);

    return {
      archetype: request.archetype,
      gamesPlayed: metrics.gamesPlayed,
      winRate: metrics.winRate,
      weights: metrics.strategyWeights,
      suggestion: adjustment.suggestion,
      convergenceGames: metrics.convergenceGames,
    };
  } catch (error) {
    throw new Error(`Failed to get strategy: ${error}`);
  }
}

/**
 * POST /api/game/simulate
 * Simulate multiple games and return statistics
 */
export async function simulateGames(request: PlaySimulationRequest): Promise<PlaySimulationResponse> {
  try {
    const playerFront = request.playerFront.map(apiCardToInternal);
    const playerMiddle = request.playerMiddle.map(apiCardToInternal);
    const playerBottom = request.playerBottom.map(apiCardToInternal);
    const numGames = request.numGames || 100;

    // Play multiple games
    let wins = 0;
    let losses = 0;
    let ties = 0;
    let totalScoreDelta = 0;

    for (let i = 0; i < numGames; i++) {
      const result = playGame(playerFront, playerMiddle, playerBottom);
      if (result.outcome === 'win') wins++;
      else if (result.outcome === 'loss') losses++;
      else ties++;
      totalScoreDelta += result.scoreDelta;
    }

    const winRate = (wins / numGames) * 100;
    const averageScoreDelta = totalScoreDelta / numGames;

    return {
      totalGames: numGames,
      wins,
      losses,
      ties,
      winRate,
      averageScoreDelta,
      summary: `Simulated ${numGames} games: ${wins} wins (${winRate.toFixed(1)}%), ${losses} losses, ${ties} ties. Average score delta: ${averageScoreDelta.toFixed(1)}`,
    };
  } catch (error) {
    throw new Error(`Failed to simulate games: ${error}`);
  }
}

/**
 * GET /api/health
 * Health check endpoint for service monitoring
 */
export function getHealth(): HealthResponse {
  try {
    // Test each service
    const gameSimulatorOk = (() => {
      try {
        const testCard: Card = { rank: '2' as any, suit: 'H' as any };
        const testHand = [testCard, testCard, testCard];
        playGame(testHand, testHand, testHand);
        return true;
      } catch {
        return false;
      }
    })();

    const opponentAnalyzerOk = (() => {
      try {
        const profile = getProfile('health-check-dummy');
        // It's ok if profile doesn't exist, service is responsive
        return true;
      } catch {
        return false;
      }
    })();

    const learningSystemOk = (() => {
      try {
        getLearningMetrics(OpponentArchetype.Balanced);
        return true;
      } catch {
        return false;
      }
    })();

    const allOk = gameSimulatorOk && opponentAnalyzerOk && learningSystemOk;

    return {
      status: allOk ? 'healthy' : 'degraded',
      services: {
        gameSimulator: gameSimulatorOk,
        opponentAnalyzer: opponentAnalyzerOk,
        learningSystem: learningSystemOk,
      },
      timestamp: new Date().toISOString(),
      version: '2.0.0',
    };
  } catch (error) {
    return {
      status: 'unhealthy',
      services: {
        gameSimulator: false,
        opponentAnalyzer: false,
        learningSystem: false,
      },
      timestamp: new Date().toISOString(),
      version: '2.0.0',
    };
  }
}

/**
 * Batch Export for Testing
 */
export const API = {
  recordHand,
  getOpponentProfile,
  getStrategy,
  simulateGames,
  getHealth,
};
