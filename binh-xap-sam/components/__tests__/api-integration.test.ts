/**
 * Phase 2: API Integration Tests
 *
 * Tests that REST API endpoints work correctly with the service layer
 * Validates per-hand sync, opponent tracking, and strategy delivery
 *
 * Coverage Target: All 5 endpoints
 */

import {
  recordHand,
  getOpponentProfile,
  getStrategy,
  simulateGames,
  getHealth,
  RecordHandRequest,
  GetStrategyRequest,
  PlaySimulationRequest,
  ApiCard,
} from '../../api/bsx_rest_api';

describe('Phase 2: REST API Integration Tests', () => {
  // Test data helpers
  const createTestCard = (): ApiCard => ({
    rank: 'A',
    suit: 'H',
  });

  const createTestHand = (): ApiCard[] => [
    { rank: 'A', suit: 'H' },
    { rank: 'K', suit: 'S' },
    { rank: 'Q', suit: 'D' },
    { rank: 'J', suit: 'C' },
    { rank: 'T', suit: 'H' },
  ];

  // ===== Test Suite 1: Record Hand Endpoint =====
  describe('POST /api/game/record-hand', () => {
    test('recordHand accepts valid request and returns response', async () => {
      const request: RecordHandRequest = {
        opponentId: 'test-opponent-1',
        playerFront: createTestCard !== undefined ? [createTestCard()] : [],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        opponentFront: [createTestCard()],
        opponentMiddle: createTestHand().slice(0, 2),
        opponentBottom: createTestHand().slice(2, 5),
      };

      const response = await recordHand(request);

      expect(response).toBeDefined();
      expect(response.success).toBe(true);
      expect(response.opponentId).toBe('test-opponent-1');
      expect(response.gameResult).toBeDefined();
      expect(['win', 'loss', 'tie']).toContain(response.gameResult.outcome);
      expect(response.gameResult.scoreDelta).toBeDefined();
      expect(typeof response.gameResult.scoreDelta).toBe('number');
    });

    test('recordHand returns updated opponent profile', async () => {
      const request: RecordHandRequest = {
        opponentId: 'test-opponent-2',
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        opponentFront: [createTestCard()],
        opponentMiddle: createTestHand().slice(0, 2),
        opponentBottom: createTestHand().slice(2, 5),
      };

      const response = await recordHand(request);

      expect(response.opponentProfile).toBeDefined();
      expect(response.opponentProfile.totalGames).toBe(1);
      expect(response.opponentProfile.wins + response.opponentProfile.losses + response.opponentProfile.ties).toBe(1);
      expect(response.opponentProfile.archetype).toBeDefined();
    });

    test('recordHand returns strategy with weights', async () => {
      const request: RecordHandRequest = {
        opponentId: 'test-opponent-3',
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        opponentFront: [createTestCard()],
        opponentMiddle: createTestHand().slice(0, 2),
        opponentBottom: createTestHand().slice(2, 5),
      };

      const response = await recordHand(request);

      expect(response.strategy).toBeDefined();
      expect(response.strategy.weights).toBeDefined();
      expect(response.strategy.weights.frontPriority).toBeGreaterThanOrEqual(0);
      expect(response.strategy.weights.middlePriority).toBeGreaterThanOrEqual(0);
      expect(response.strategy.weights.bottomPriority).toBeGreaterThanOrEqual(0);
      expect(response.strategy.suggestion).toBeDefined();
    });

    test('recordHand accumulates stats across multiple calls', async () => {
      const opponentId = 'test-opponent-4';

      // First game
      const request1: RecordHandRequest = {
        opponentId,
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        opponentFront: [createTestCard()],
        opponentMiddle: createTestHand().slice(0, 2),
        opponentBottom: createTestHand().slice(2, 5),
      };

      const response1 = await recordHand(request1);
      expect(response1.opponentProfile.totalGames).toBe(1);

      // Second game with same opponent
      const request2: RecordHandRequest = {
        opponentId,
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        opponentFront: [createTestCard()],
        opponentMiddle: createTestHand().slice(0, 2),
        opponentBottom: createTestHand().slice(2, 5),
      };

      const response2 = await recordHand(request2);
      expect(response2.opponentProfile.totalGames).toBe(2);
    });
  });

  // ===== Test Suite 2: Get Opponent Endpoint =====
  describe('GET /api/game/opponent', () => {
    test('getOpponentProfile returns valid profile', async () => {
      // First create an opponent via recordHand
      const request: RecordHandRequest = {
        opponentId: 'test-opponent-5',
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        opponentFront: [createTestCard()],
        opponentMiddle: createTestHand().slice(0, 2),
        opponentBottom: createTestHand().slice(2, 5),
      };

      await recordHand(request);

      // Now retrieve the profile
      const profile = getOpponentProfile('test-opponent-5');

      expect(profile).toBeDefined();
      expect(profile.opponentId).toBe('test-opponent-5');
      expect(profile.totalGames).toBeGreaterThan(0);
      expect(profile.archetype).toBeDefined();
      expect(profile.statistics).toBeDefined();
    });

    test('getOpponentProfile throws on non-existent opponent', () => {
      expect(() => {
        getOpponentProfile('non-existent-opponent-xyz');
      }).toThrow();
    });

    test('getOpponentProfile returns statistics', async () => {
      const opponentId = 'test-opponent-6';

      // Create opponent
      const request: RecordHandRequest = {
        opponentId,
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        opponentFront: [createTestCard()],
        opponentMiddle: createTestHand().slice(0, 2),
        opponentBottom: createTestHand().slice(2, 5),
      };

      await recordHand(request);

      // Get profile
      const profile = getOpponentProfile(opponentId);

      expect(profile.statistics.aggressionScore).toBeGreaterThanOrEqual(0);
      expect(profile.statistics.aggressionScore).toBeLessThanOrEqual(100);
      expect(profile.statistics.frontHandAvgStrength).toBeGreaterThanOrEqual(0);
      expect(profile.statistics.strengthVariance).toBeGreaterThanOrEqual(0);
    });
  });

  // ===== Test Suite 3: Get Strategy Endpoint =====
  describe('POST /api/game/strategy', () => {
    test('getStrategy returns valid strategy response', () => {
      const request: GetStrategyRequest = {
        archetype: 'AGGRESSIVE',
      };

      const response = getStrategy(request);

      expect(response).toBeDefined();
      expect(response.archetype).toBe('AGGRESSIVE');
      expect(response.weights).toBeDefined();
      expect(response.gamesPlayed).toBeGreaterThanOrEqual(0);
      expect(response.winRate).toBeGreaterThanOrEqual(0);
    });

    test('getStrategy returns valid weights for all archetypes', () => {
      const archetypes = ['AGGRESSIVE', 'CONSERVATIVE', 'BALANCED', 'ADAPTIVE'];

      archetypes.forEach((archetype) => {
        const request: GetStrategyRequest = { archetype };
        const response = getStrategy(request);

        expect(response.weights.frontPriority).toBeGreaterThanOrEqual(0);
        expect(response.weights.middlePriority).toBeGreaterThanOrEqual(0);
        expect(response.weights.bottomPriority).toBeGreaterThanOrEqual(0);
      });
    });

    test('getStrategy returns suggestion', () => {
      const request: GetStrategyRequest = {
        archetype: 'BALANCED',
      };

      const response = getStrategy(request);

      expect(response.suggestion).toBeDefined();
      expect(typeof response.suggestion).toBe('string');
      expect(response.suggestion.length).toBeGreaterThan(0);
    });
  });

  // ===== Test Suite 4: Simulate Games Endpoint =====
  describe('POST /api/game/simulate', () => {
    test('simulateGames returns valid statistics', async () => {
      const request: PlaySimulationRequest = {
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        numGames: 10,
      };

      const response = await simulateGames(request);

      expect(response).toBeDefined();
      expect(response.totalGames).toBe(10);
      expect(response.wins + response.losses + response.ties).toBe(10);
      expect(response.winRate).toBeGreaterThanOrEqual(0);
      expect(response.winRate).toBeLessThanOrEqual(100);
    });

    test('simulateGames uses default numGames if not specified', async () => {
      const request: PlaySimulationRequest = {
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
      };

      const response = await simulateGames(request);

      expect(response.totalGames).toBe(100); // Default
    });

    test('simulateGames returns valid summary string', async () => {
      const request: PlaySimulationRequest = {
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        numGames: 5,
      };

      const response = await simulateGames(request);

      expect(response.summary).toBeDefined();
      expect(response.summary).toContain('5');
      expect(response.summary.length).toBeGreaterThan(0);
    });

    test('simulateGames accumulates scores correctly', async () => {
      const request: PlaySimulationRequest = {
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        numGames: 20,
      };

      const response = await simulateGames(request);

      const totalOutcomes = response.wins + response.losses + response.ties;
      expect(totalOutcomes).toBe(20);
      expect(Math.abs(response.winRate - (response.wins / 20) * 100)).toBeLessThan(0.01);
    });
  });

  // ===== Test Suite 5: Health Check Endpoint =====
  describe('GET /api/health', () => {
    test('getHealth returns valid health response', () => {
      const response = getHealth();

      expect(response).toBeDefined();
      expect(['healthy', 'degraded', 'unhealthy']).toContain(response.status);
      expect(response.services).toBeDefined();
      expect(response.services.gameSimulator).toBeDefined();
      expect(response.services.opponentAnalyzer).toBeDefined();
      expect(response.services.learningSystem).toBeDefined();
      expect(response.timestamp).toBeDefined();
      expect(response.version).toBeDefined();
    });

    test('getHealth timestamp is valid ISO string', () => {
      const response = getHealth();

      // Should be valid ISO string
      expect(() => new Date(response.timestamp)).not.toThrow();
      const date = new Date(response.timestamp);
      expect(date.getTime()).toBeLessThanOrEqual(Date.now() + 1000); // Within 1 second
    });

    test('getHealth reports healthy status when services operational', () => {
      const response = getHealth();

      // All services should be operational
      if (response.status === 'healthy') {
        expect(response.services.gameSimulator).toBe(true);
        expect(response.services.opponentAnalyzer).toBe(true);
        expect(response.services.learningSystem).toBe(true);
      }
    });
  });

  // ===== Integration Test Suite 6: End-to-End Flow =====
  describe('End-to-End API Flow', () => {
    test('full API workflow: record → retrieve → strategy → simulate', async () => {
      const opponentId = 'test-e2e-opponent-1';

      // Step 1: Record a hand
      const recordRequest: RecordHandRequest = {
        opponentId,
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        opponentFront: [createTestCard()],
        opponentMiddle: createTestHand().slice(0, 2),
        opponentBottom: createTestHand().slice(2, 5),
      };

      const recordResponse = await recordHand(recordRequest);
      expect(recordResponse.success).toBe(true);

      // Step 2: Retrieve opponent profile
      const profile = getOpponentProfile(opponentId);
      expect(profile.totalGames).toBe(1);

      // Step 3: Get strategy for opponent archetype
      const strategyRequest: GetStrategyRequest = {
        archetype: profile.archetype,
      };

      const strategy = getStrategy(strategyRequest);
      expect(strategy.weights).toBeDefined();

      // Step 4: Simulate games with that strategy
      const simulateRequest: PlaySimulationRequest = {
        playerFront: [createTestCard()],
        playerMiddle: createTestHand().slice(0, 2),
        playerBottom: createTestHand().slice(2, 5),
        numGames: 5,
      };

      const simResponse = await simulateGames(simulateRequest);
      expect(simResponse.totalGames).toBe(5);

      // Step 5: Verify health is good
      const health = getHealth();
      expect(health.status).toBe('healthy');
    });
  });
});
