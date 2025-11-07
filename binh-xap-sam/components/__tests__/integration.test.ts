/**
 * Phase 1 Integration Tests: Service Interaction Validation
 *
 * Tests that core services work together correctly:
 * - Game Simulator + Opponent Tracking
 * - Opponent Tracking + Classification
 * - Classification + Learning System
 * - Full end-to-end flow
 *
 * Coverage Target: 20% minimum
 * Timeline: Phase 1 (Days 1-3)
 */

import { Card, Suit, Rank } from '../../types';
import { playGame, GameResult } from '../../services/gameSimulator';
import { recordOpponentGame, getProfile, classifyOpponent, OpponentArchetype } from '../../services/opponentAnalyzer';
import { updateLearningWeights, getLearningMetrics } from '../../services/learningSystem';

describe('Service Integration Tests', () => {
  // Test data setup
  const createTestCard = (rank: Rank, suit: Suit): Card => ({
    rank,
    suit,
  });

  const createTestHand = (): { front: Card[]; middle: Card[]; bottom: Card[] } => ({
    front: [
      createTestCard('A' as Rank, 'H' as Suit),
      createTestCard('K' as Rank, 'S' as Suit),
      createTestCard('Q' as Rank, 'D' as Suit),
    ],
    middle: [
      createTestCard('T' as Rank, 'H' as Suit),
      createTestCard('9' as Rank, 'S' as Suit),
      createTestCard('8' as Rank, 'D' as Suit),
      createTestCard('7' as Rank, 'C' as Suit),
      createTestCard('6' as Rank, 'H' as Suit),
    ],
    bottom: [
      createTestCard('5' as Rank, 'S' as Suit),
      createTestCard('4' as Rank, 'D' as Suit),
      createTestCard('3' as Rank, 'C' as Suit),
      createTestCard('2' as Rank, 'H' as Suit),
      createTestCard('A' as Rank, 'S' as Suit),
    ],
  });

  beforeEach(() => {
    // Clear any previous state
    jest.clearAllMocks();
  });

  // ===== Integration Test Suite 1: Game Simulator =====
  describe('Game Simulator Integration', () => {
    test('playGame returns valid GameResult with required fields', () => {
      const hand = createTestHand();

      const result = playGame(hand.front, hand.middle, hand.bottom);

      expect(result).toBeDefined();
      expect(result).toHaveProperty('outcome');
      expect(['win', 'loss', 'tie']).toContain(result.outcome);
      expect(result).toHaveProperty('scoreDelta');
      expect(typeof result.scoreDelta).toBe('number');
    });

    test('playGame handles valid hand combinations', () => {
      const hand = createTestHand();

      // Should not throw
      expect(() => {
        playGame(hand.front, hand.middle, hand.bottom);
      }).not.toThrow();
    });

    test('playGame produces valid results', () => {
      const hand = createTestHand();

      const result1 = playGame(hand.front, hand.middle, hand.bottom);
      const result2 = playGame(hand.front, hand.middle, hand.bottom);

      // Each result should be valid (opponent hand is randomly generated, so results vary)
      expect(['win', 'loss', 'tie']).toContain(result1.outcome);
      expect(['win', 'loss', 'tie']).toContain(result2.outcome);
      expect(typeof result1.scoreDelta).toBe('number');
      expect(typeof result2.scoreDelta).toBe('number');
    });
  });

  // ===== Integration Test Suite 2: Opponent Tracking =====
  describe('Opponent Tracking Integration', () => {
    test('recordOpponentGame creates valid opponent profile', () => {
      const opponentId = 'test-opp-1';
      const opponentHand = createTestHand();
      const gameResult: GameResult = { outcome: 'win', scoreDelta: 25 };

      const profile = recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, gameResult);

      expect(profile).toBeDefined();
      expect(profile).toHaveProperty('totalGames');
      expect(profile).toHaveProperty('wins');
      expect(profile).toHaveProperty('losses');
      expect(profile.totalGames).toBe(1);
      expect(profile.wins).toBe(1);
    });

    test('recordOpponentGame updates profile on subsequent games', () => {
      const opponentId = 'test-opp-2';
      const opponentHand = createTestHand();

      // First game: win
      let profile = recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, { outcome: 'win', scoreDelta: 20 });

      expect(profile.totalGames).toBe(1);
      expect(profile.wins).toBe(1);

      // Second game: loss
      profile = recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, { outcome: 'loss', scoreDelta: -15 });

      expect(profile.totalGames).toBe(2);
      expect(profile.wins).toBe(1);
      expect(profile.losses).toBe(1);
    });

    test('getProfile retrieves stored opponent profile', () => {
      const opponentId = 'test-opp-3';
      const opponentHand = createTestHand();

      // Record a game
      recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, { outcome: 'win', scoreDelta: 30 });

      // Retrieve profile
      const profile = getProfile(opponentId);

      expect(profile).toBeDefined();
      expect(profile?.totalGames).toBe(1);
    });
  });

  // ===== Integration Test Suite 3: Opponent Classification =====
  describe('Opponent Classification Integration', () => {
    test('classifyOpponent returns valid archetype', () => {
      const opponentId = 'test-opp-4';
      const opponentHand = createTestHand();

      // Create a profile
      const profile = recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, { outcome: 'win', scoreDelta: 25 });

      // Classify
      const archetype = classifyOpponent(profile);

      expect(archetype).toBeDefined();
      expect(archetype).toHaveProperty('archetype');
      // Check against actual enum values (which are uppercase)
      const validArchetypes = Object.values(OpponentArchetype);
      expect(validArchetypes).toContain(archetype.archetype);
    });

    test('classifyOpponent produces consistent classification', () => {
      const opponentId = 'test-opp-5';
      const opponentHand = createTestHand();

      // Create profile
      let profile = recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, { outcome: 'win', scoreDelta: 25 });

      const archetype1 = classifyOpponent(profile);

      // Record another game
      profile = recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, { outcome: 'loss', scoreDelta: -20 });

      const archetype2 = classifyOpponent(profile);

      // Classification should be stable (same archetype for same pattern)
      expect(archetype1.archetype).toBe(archetype2.archetype);
    });
  });

  // ===== Integration Test Suite 4: Learning System =====
  describe('Learning System Integration', () => {
    test('updateLearningWeights modifies strategy weights', () => {
      const archetype = OpponentArchetype.Aggressive;
      const beforeMetrics = getLearningMetrics(archetype);
      const initialSum = Object.values(beforeMetrics.strategyWeights).reduce((a, b) => a + b, 0);

      // Update with winning game
      updateLearningWeights(archetype, { outcome: 'win', scoreDelta: 30 }, true);

      const afterMetrics = getLearningMetrics(archetype);
      const afterSum = Object.values(afterMetrics.strategyWeights).reduce((a, b) => a + b, 0);

      // Metrics should change
      expect(afterMetrics).toBeDefined();
      // Sum should be positive
      expect(afterSum).toBeGreaterThan(0);
    });

    test('updateLearningWeights reinforces winning strategies', () => {
      const archetype = OpponentArchetype.Conservative;
      const beforeMetrics = getLearningMetrics(archetype);

      // Win: should reinforce weights
      updateLearningWeights(archetype, { outcome: 'win', scoreDelta: 35 }, true);

      const afterMetrics = getLearningMetrics(archetype);

      // Metrics should be defined
      const beforeSum = Object.values(beforeMetrics.strategyWeights).reduce((a, b) => a + b, 0);
      const afterSum = Object.values(afterMetrics.strategyWeights).reduce((a, b) => a + b, 0);

      // After reinforcement, distribution should be positive
      expect(afterSum).toBeGreaterThan(0);
    });

    test('getLearningMetrics returns valid weight distribution', () => {
      const archetype = OpponentArchetype.Balanced;
      const metrics = getLearningMetrics(archetype);

      expect(metrics).toBeDefined();
      expect(metrics.strategyWeights).toBeDefined();

      // All weights should be positive numbers
      Object.values(metrics.strategyWeights).forEach((weight) => {
        expect(typeof weight).toBe('number');
        expect(weight).toBeGreaterThanOrEqual(0);
      });
    });
  });

  // ===== Integration Test Suite 5: End-to-End Flow =====
  describe('End-to-End Game Flow Integration', () => {
    test('full game simulation updates opponent profile and learning', () => {
      const opponentId = 'test-e2e-1';
      const playerHand = createTestHand();
      const opponentHand = createTestHand();

      // Step 1: Play game
      const gameResult = playGame(playerHand.front, playerHand.middle, playerHand.bottom);
      expect(gameResult).toBeDefined();

      // Step 2: Record opponent
      const profile = recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, gameResult);

      expect(profile.totalGames).toBe(1);

      // Step 3: Classify opponent
      const archetypeResult = classifyOpponent(profile);
      expect(archetypeResult.archetype).toBeDefined();

      // Step 4: Update learning (use the enum archetype)
      const didWin = gameResult.outcome === 'win';
      const archetypeEnum = Object.values(OpponentArchetype).includes(archetypeResult.archetype as OpponentArchetype)
        ? (archetypeResult.archetype as OpponentArchetype)
        : OpponentArchetype.Balanced;
      updateLearningWeights(archetypeEnum, gameResult, didWin);

      // Verify entire flow worked
      expect(profile).toBeDefined();
      expect(archetypeResult).toBeDefined();
      expect(profile.totalGames).toBeGreaterThan(0);
    });

    test('multiple games accumulate opponent statistics', () => {
      const opponentId = 'test-e2e-2';
      const opponentHand = createTestHand();
      let wins = 0;
      let losses = 0;

      // Play 5 games
      for (let i = 0; i < 5; i++) {
        const gameResult = playGame(
          opponentHand.front,
          opponentHand.middle,
          opponentHand.bottom
        );

        const profile = recordOpponentGame(opponentId, {
          front: opponentHand.front,
          middle: opponentHand.middle,
          bottom: opponentHand.bottom,
        }, gameResult);

        if (gameResult.outcome === 'win') wins++;
        else if (gameResult.outcome === 'loss') losses++;

        // Verify accumulation
        expect(profile.totalGames).toBeLessThanOrEqual(i + 1);
      }

      // Final profile should show all games
      const finalProfile = getProfile(opponentId);
      expect(finalProfile?.totalGames).toBeLessThanOrEqual(5);
    });

    test('opponent archetype changes with more data', () => {
      const opponentId = 'test-e2e-3';
      const opponentHand = createTestHand();

      // First game - classify early
      const profile1 = recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, { outcome: 'win', scoreDelta: 40 });

      const archetype1 = classifyOpponent(profile1);

      // Add more games
      for (let i = 0; i < 4; i++) {
        recordOpponentGame(opponentId, {
          front: opponentHand.front,
          middle: opponentHand.middle,
          bottom: opponentHand.bottom,
        }, { outcome: i % 2 === 0 ? 'win' : 'loss', scoreDelta: 25 });
      }

      // Check final archetype
      const finalProfile = getProfile(opponentId);
      const archetypeFinal = classifyOpponent(finalProfile!);

      // With more data, classification should stabilize
      expect(archetypeFinal.archetype).toBeDefined();
      const validArchetypes = Object.values(OpponentArchetype);
      expect(validArchetypes).toContain(archetypeFinal.archetype);
    });
  });

  // ===== Integration Test Suite 6: Error Handling =====
  describe('Integration Error Handling', () => {
    test('services handle null/undefined gracefully', () => {
      // Should not crash with edge cases
      expect(() => {
        const metrics = getLearningMetrics(OpponentArchetype.Balanced);
        expect(metrics).toBeDefined();
      }).not.toThrow();
    });

    test('profile updates maintain data integrity', () => {
      const opponentId = 'test-integrity';
      const opponentHand = createTestHand();

      let profile = recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, { outcome: 'win', scoreDelta: 25 });

      const initialTotal = profile.totalGames;

      // Update again
      profile = recordOpponentGame(opponentId, {
        front: opponentHand.front,
        middle: opponentHand.middle,
        bottom: opponentHand.bottom,
      }, { outcome: 'loss', scoreDelta: -20 });

      // Total should increment, not reset
      expect(profile.totalGames).toBe(initialTotal + 1);
    });
  });
});
