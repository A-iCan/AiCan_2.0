import request from 'supertest';
import app from '../src/app';
import { Card, Rank, Suit } from '../types';

describe('Chinese Poker REST API Integration Tests', () => {
  
  describe('GET /health', () => {
    it('should return health status', async () => {
      const res = await request(app).get('/health');
      expect(res.status).toBe(200);
      expect(res.body.status).toBe('healthy');
      expect(res.body.service).toBe('chinese-poker-api');
    });
  });

  describe('POST /api/v1/arrange', () => {
    it('should return optimal arrangement for 13 cards', async () => {
      const cards = [
        { rank: 'A', suit: 'S' }, { rank: 'K', suit: 'S' }, { rank: 'Q', suit: 'S' },
        { rank: 'J', suit: 'S' }, { rank: 'T', suit: 'S' }, { rank: '9', suit: 'S' },
        { rank: '8', suit: 'S' }, { rank: '7', suit: 'S' }, { rank: '6', suit: 'S' },
        { rank: '5', suit: 'S' }, { rank: '4', suit: 'S' }, { rank: '3', suit: 'S' },
        { rank: '2', suit: 'S' }
      ];
      
      const res = await request(app)
        .post('/api/v1/arrange')
        .send({ cards });
      
      expect(res.status).toBe(200);
      expect(res.body.success).toBe(true);
      expect(res.body.arrangement.frontHand).toHaveLength(3);
      expect(res.body.arrangement.middleHand).toHaveLength(5);
      expect(res.body.arrangement.bottomHand).toHaveLength(5);
    });

    it('should return 400 for invalid card count', async () => {
      const res = await request(app)
        .post('/api/v1/arrange')
        .send({ cards: [{ rank: 'A', suit: 'S' }] });
      
      expect(res.status).toBe(400);
      expect(res.body.error).toBe('Validation error');
    });
  });

  describe('POST /api/v1/simulate', () => {
    it('should run Monte Carlo simulation', async () => {
      const cards = Array.from({ length: 13 }, (_, i) => ({
        rank: ['A', 'K', 'Q', 'J', 'T', '9', '8', '7', '6', '5', '4', '3', '2'][i] as Rank,
        suit: 'S' as Suit
      }));
      
      const res = await request(app)
        .post('/api/v1/simulate')
        .send({ cards, numGames: 100, numOpponents: 3 });
      
      expect(res.status).toBe(200);
      expect(res.body.success).toBe(true);
      expect(res.body.simulation.numGames).toBe(100);
      expect(res.body.simulation.numOpponents).toBe(3);
      expect(res.body.simulation.winRate).toBeGreaterThanOrEqual(0);
      expect(res.body.simulation.winRate).toBeLessThanOrEqual(1);
    });

    it('should return 400 for invalid numGames', async () => {
      const cards = Array(13).fill({ rank: 'A', suit: 'S' });
      const res = await request(app)
        .post('/api/v1/simulate')
        .send({ cards, numGames: 0 });
      
      expect(res.status).toBe(400);
    });
  });

  describe('POST /api/v1/evaluate', () => {
    it('should evaluate valid arrangement', async () => {
      const requestBody = {
        frontHand: [{ rank: 'A', suit: 'S' }, { rank: 'K', suit: 'S' }, { rank: 'Q', suit: 'S' }],
        middleHand: Array(5).fill({ rank: 'J', suit: 'S' }),
        bottomHand: Array(5).fill({ rank: 'T', suit: 'S' })
      };
      
      const res = await request(app)
        .post('/api/v1/evaluate')
        .send(requestBody);
      
      expect(res.status).toBe(200);
      expect(res.body.success).toBe(true);
      expect(res.body.evaluation.isValid).toBeDefined();
      expect(res.body.evaluation.frontHand.handType).toBeDefined();
    });

    it('should return 400 for invalid hand sizes', async () => {
      const res = await request(app)
        .post('/api/v1/evaluate')
        .send({
          frontHand: [{ rank: 'A', suit: 'S' }],
          middleHand: [],
          bottomHand: []
        });
      
      expect(res.status).toBe(400);
    });
  });

  describe('GET /api/v1/profiles/:id', () => {
    it('should return 404 for non-existent profile', async () => {
      const res = await request(app).get('/api/v1/profiles/nonexistent');
      expect(res.status).toBe(404);
    });
  });

  describe('POST /api/v1/profiles/update', () => {
    it('should update opponent profile', async () => {
      const res = await request(app)
        .post('/api/v1/profiles/update')
        .send({
          opponentId: 'test-opponent',
          frontHand: [{ rank: 'A', suit: 'S' }, { rank: 'K', suit: 'S' }, { rank: 'Q', suit: 'S' }],
          middleHand: Array(5).fill({ rank: 'J', suit: 'S' }),
          bottomHand: Array(5).fill({ rank: 'T', suit: 'S' }),
          outcome: 'win'
        });
      
      expect(res.status).toBe(200);
      expect(res.body.success).toBe(true);
    });
  });
});

