import { describe, it, expect } from '@jest/globals';
import request from 'supertest';
import app from '../server';

describe('Binh Xap Sam REST API', () => {
  describe('POST /v1/arrangement/suggest', () => {
    it('should return valid arrangement for 13 cards (heuristic mode)', async () => {
      const response = await request(app)
        .post('/v1/arrangement/suggest')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          mode: 'heuristic',
        })
        .expect(200);

      expect(response.body.ok).toBe(true);
      expect(response.body.top).toHaveLength(3);
      expect(response.body.middle).toHaveLength(5);
      expect(response.body.bottom).toHaveLength(5);
      expect(response.body.valid).toBe(true);
      expect(response.body.foul).toBe(false);
      expect(response.body.reasoning).toBeDefined();
      expect(response.body.score).toBeDefined();
    });

    it('should reject invalid card count', async () => {
      const response = await request(app)
        .post('/v1/arrangement/suggest')
        .send({
          cards: ['AS', 'AH'], // Only 2 cards
          mode: 'heuristic',
        })
        .expect(400);

      expect(response.body.ok).toBe(false);
      expect(response.body.error).toBeDefined();
    });

    it('should reject invalid card format', async () => {
      const response = await request(app)
        .post('/v1/arrangement/suggest')
        .send({
          cards: ['INVALID', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          mode: 'heuristic',
        })
        .expect(400);

      expect(response.body.ok).toBe(false);
    });
  });

  describe('POST /v1/arrangement/simulate', () => {
    it('should return simulation results with bounded rollouts', async () => {
      const response = await request(app)
        .post('/v1/arrangement/simulate')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          rollouts: 1000,
          players: 4,
        })
        .expect(200);

      expect(response.body.ok).toBe(true);
      expect(response.body.best).toBeDefined();
      expect(response.body.best.top).toHaveLength(3);
      expect(response.body.best.middle).toHaveLength(5);
      expect(response.body.best.bottom).toHaveLength(5);
      expect(response.body.expected_score).toBeDefined();
      expect(response.body.variance).toBeDefined();
      expect(response.body.confidence_interval).toBeDefined();
      expect(response.body.details.tested).toBeLessThanOrEqual(10000); // NNP cap
    });

    it('should enforce rollout cap (Non-Negative Production)', async () => {
      const response = await request(app)
        .post('/v1/arrangement/simulate')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          rollouts: 50000, // Exceeds cap
          players: 4,
        })
        .expect(200);

      expect(response.body.details.tested).toBeLessThanOrEqual(10000);
    });

    it('should reject invalid rollouts', async () => {
      const response = await request(app)
        .post('/v1/arrangement/simulate')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          rollouts: 50, // Below minimum
          players: 4,
        })
        .expect(400);

      expect(response.body.ok).toBe(false);
    });
  });

  describe('POST /v1/opponent/update', () => {
    it('should update opponent profile', async () => {
      const response = await request(app)
        .post('/v1/opponent/update')
        .send({
          opponentId: 'test-opponent-1',
          frontHand: ['AS', 'AH', 'AD'],
          middleHand: ['KS', 'KH', 'KD', 'QS', 'QH'],
          bottomHand: ['JD', 'TC', '9C', '8D', '7D'],
          outcome: 'win',
        })
        .expect(200);

      expect(response.body.ok).toBe(true);
      expect(response.body.opponentId).toBe('test-opponent-1');
    });
  });

  describe('GET /health', () => {
    it('should return health status', async () => {
      const response = await request(app)
        .get('/health')
        .expect(200);

      expect(response.body.ok).toBe(true);
      expect(response.body.service).toBe('bxs-api');
      expect(response.body.version).toBeDefined();
    });
  });
});
