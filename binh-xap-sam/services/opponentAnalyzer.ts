/**
 * Phase 6B: Opponent Pattern Tracking & Analysis
 *
 * Tracks opponent behavior across games and builds statistical profiles
 * to detect patterns and classify opponent archetypes.
 *
 * Component 1 of Phase 6B (3-4 hours estimated)
 */

import { Card, Rank } from '../types';
import { ArrangementProposal, evaluateHandStrength } from './arrangementOptimizer';
import { GameResult } from './gameSimulator';

/**
 * Opponent archetype classification
 */
export enum OpponentArchetype {
  Aggressive = 'AGGRESSIVE',      // Risks early hands, strong bottom
  Conservative = 'CONSERVATIVE',  // Protects early position, weak front
  Balanced = 'BALANCED',          // Evenly distributed strength
  Adaptive = 'ADAPTIVE',          // Changes strategy based on cards
  Unknown = 'UNKNOWN',            // Not enough data to classify
}

/**
 * Statistical profile of an opponent's playing patterns
 */
export interface OpponentProfile {
  playerId: string;
  totalGames: number;
  lastUpdated: Date;

  // Arrangement history
  arrangements: {
    frontHands: Card[][];
    middleHands: Card[][];
    bottomHands: Card[][];
  };

  // Statistical measures
  statistics: {
    aggressionScore: number;        // 0-100 (conservative to aggressive)
    frontHandAvgStrength: number;   // Average hand strength in front position
    middleHandAvgStrength: number;  // Average hand strength in middle position
    bottomHandAvgStrength: number;  // Average hand strength in bottom position
    strengthVariance: number;       // How much opponent varies strategy
  };

  // Archetype information
  archetype: OpponentArchetype;
  archetypeConfidence: number;     // 0-1 confidence score
  archetypeHistory: OpponentArchetype[];  // Track changes over time

  // Performance metrics (direct properties for easier access)
  wins: number;
  losses: number;
  ties: number;
  winRate: number;  // Opponent's win rate against us

  // Nested performance metrics (kept for backward compatibility)
  performanceMetrics: {
    wins: number;
    losses: number;
    ties: number;
    winRate: number;  // Opponent's win rate against us
  };
}

/**
 * In-memory storage for opponent profiles
 */
const opponentProfiles = new Map<string, OpponentProfile>();

/**
 * Initialize or retrieve opponent profile
 */
export function getOrCreateProfile(opponentId: string): OpponentProfile {
  if (opponentProfiles.has(opponentId)) {
    return opponentProfiles.get(opponentId)!;
  }

  const newProfile: OpponentProfile = {
    playerId: opponentId,
    totalGames: 0,
    lastUpdated: new Date(),
    arrangements: {
      frontHands: [],
      middleHands: [],
      bottomHands: [],
    },
    statistics: {
      aggressionScore: 50,      // Default: neutral
      frontHandAvgStrength: 0,
      middleHandAvgStrength: 0,
      bottomHandAvgStrength: 0,
      strengthVariance: 0,
    },
    archetype: OpponentArchetype.Unknown,
    archetypeConfidence: 0,
    archetypeHistory: [],
    // Direct properties for easier access
    wins: 0,
    losses: 0,
    ties: 0,
    winRate: 0,
    // Nested for backward compatibility
    performanceMetrics: {
      wins: 0,
      losses: 0,
      ties: 0,
      winRate: 0,
    },
  };

  opponentProfiles.set(opponentId, newProfile);
  return newProfile;
}

/**
 * Record a game result for an opponent
 */
export function recordOpponentGame(
  opponentId: string,
  opponentArrangement: {
    front: Card[];
    middle: Card[];
    bottom: Card[];
  },
  gameResult: GameResult
): OpponentProfile {
  const profile = getOrCreateProfile(opponentId);

  // Record arrangement
  profile.arrangements.frontHands.push(opponentArrangement.front);
  profile.arrangements.middleHands.push(opponentArrangement.middle);
  profile.arrangements.bottomHands.push(opponentArrangement.bottom);

  // Update game count
  profile.totalGames++;
  profile.lastUpdated = new Date();

  // Update performance metrics (both direct and nested for backward compatibility)
  if (gameResult.outcome === 'win') {
    profile.performanceMetrics.wins++;
    profile.wins++;
  } else if (gameResult.outcome === 'loss') {
    profile.performanceMetrics.losses++;
    profile.losses++;
  } else {
    profile.performanceMetrics.ties++;
    profile.ties++;
  }

  profile.performanceMetrics.winRate =
    (profile.performanceMetrics.wins / profile.totalGames) * 100;
  profile.winRate =
    (profile.wins / profile.totalGames) * 100;

  // Update statistics
  updateProfileStatistics(profile);

  // Reclassify if enough data
  if (profile.totalGames >= 10) {
    const newArchetype = classifyOpponent(profile);
    if (newArchetype.archetype !== profile.archetype) {
      profile.archetypeHistory.push(profile.archetype);
      profile.archetype = newArchetype.archetype;
      profile.archetypeConfidence = newArchetype.confidence;
    }
  }

  return profile;
}

/**
 * Update statistical measures for a profile
 */
function updateProfileStatistics(profile: OpponentProfile): void {
  if (profile.totalGames === 0) return;

  // Calculate average hand strengths
  const frontStrengths = profile.arrangements.frontHands.map(
    (cards) => evaluateHandStrength(cards).score
  );
  const middleStrengths = profile.arrangements.middleHands.map(
    (cards) => evaluateHandStrength(cards).score
  );
  const bottomStrengths = profile.arrangements.bottomHands.map(
    (cards) => evaluateHandStrength(cards).score
  );

  const avgFront = frontStrengths.reduce((a, b) => a + b, 0) / profile.totalGames;
  const avgMiddle = middleStrengths.reduce((a, b) => a + b, 0) / profile.totalGames;
  const avgBottom = bottomStrengths.reduce((a, b) => a + b, 0) / profile.totalGames;

  profile.statistics.frontHandAvgStrength = avgFront;
  profile.statistics.middleHandAvgStrength = avgMiddle;
  profile.statistics.bottomHandAvgStrength = avgBottom;

  // Calculate aggression score (0-100)
  // Aggressive: prefers strong bottom, weak front
  // Conservative: prefers strong front, weak bottom
  const bottomFrontDiff = avgBottom - avgFront;
  const aggressionScore = Math.min(100, Math.max(0, 50 + (bottomFrontDiff / 100) * 50));
  profile.statistics.aggressionScore = aggressionScore;

  // Calculate strength variance (how much strategy varies)
  const allStrengths = [...frontStrengths, ...middleStrengths, ...bottomStrengths];
  const meanStrength = allStrengths.reduce((a, b) => a + b, 0) / allStrengths.length;
  const variance =
    allStrengths.reduce((sum, s) => sum + Math.pow(s - meanStrength, 2), 0) /
    allStrengths.length;
  profile.statistics.strengthVariance = Math.sqrt(variance);
}

/**
 * Classify opponent into archetype
 */
export function classifyOpponent(
  profile: OpponentProfile
): {
  archetype: OpponentArchetype;
  confidence: number;
} {
  if (profile.totalGames < 5) {
    return { archetype: OpponentArchetype.Unknown, confidence: 0 };
  }

  const {
    aggressionScore,
    frontHandAvgStrength,
    bottomHandAvgStrength,
    strengthVariance,
  } = profile.statistics;

  let archetype = OpponentArchetype.Balanced;
  let confidence = 0.5;

  // Determine archetype based on statistics
  if (aggressionScore > 65) {
    // Aggressive: strong bottom, weak front, high aggression
    archetype = OpponentArchetype.Aggressive;
    confidence = Math.min(1, (aggressionScore - 65) / 35 + 0.5);
  } else if (aggressionScore < 35) {
    // Conservative: strong front, weak bottom, low aggression
    archetype = OpponentArchetype.Conservative;
    confidence = Math.min(1, (35 - aggressionScore) / 35 + 0.5);
  } else if (strengthVariance > 150) {
    // Adaptive: high variance in arrangement
    archetype = OpponentArchetype.Adaptive;
    confidence = Math.min(1, strengthVariance / 300);
  } else {
    // Balanced: evenly distributed
    archetype = OpponentArchetype.Balanced;
    confidence = 0.7;
  }

  return { archetype, confidence };
}

/**
 * Get all opponent profiles (for debugging/analytics)
 */
export function getAllProfiles(): Map<string, OpponentProfile> {
  return new Map(opponentProfiles);
}

/**
 * Clear all profiles (for testing)
 */
export function clearAllProfiles(): void {
  opponentProfiles.clear();
}

/**
 * Get profile for specific opponent
 */
export function getProfile(opponentId: string): OpponentProfile | undefined {
  return opponentProfiles.get(opponentId);
}

/**
 * Export profiles to JSON (for persistence)
 */
export function exportProfiles(): string {
  const profilesData = Array.from(opponentProfiles.entries()).map(([id, profile]) => ({
    ...profile,
    lastUpdated: profile.lastUpdated.toISOString(),
  }));
  return JSON.stringify(profilesData, null, 2);
}

/**
 * Import profiles from JSON
 */
export function importProfiles(jsonData: string): void {
  try {
    const profilesData = JSON.parse(jsonData);
    opponentProfiles.clear();

    profilesData.forEach((profileData: any) => {
      const profile: OpponentProfile = {
        ...profileData,
        lastUpdated: new Date(profileData.lastUpdated),
      };
      opponentProfiles.set(profile.playerId, profile);
    });
  } catch (error) {
    console.error('Failed to import profiles:', error);
  }
}
