import request from 'supertest';
import express from 'express';
import bsxRouter from './routes/bsx';

const app = express();
app.use(express.json());
app.use('/v1/bsx', bsxRouter);

describe('BSX API Routes', () => {
  describe('POST /v1/bsx/analyze', () => {
    it('should return 200 with valid card input', async () => {
      const response = await request(app)
        .post('/v1/bsx/analyze')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          ruleset: 'standard',
        });
      
      expect(response.status).toBe(200);
      expect(response.body).toHaveProperty('best_set');
      expect(response.body).toHaveProperty('ev_units');
      expect(response.body).toHaveProperty('royalties');
      expect(response.body).toHaveProperty('foul');
      expect(response.body).toHaveProperty('explanations');
      expect(response.body.foul).toBe(false);
    });
    
    it('should return 400 with invalid card count', async () => {
      const response = await request(app)
        .post('/v1/bsx/analyze')
        .send({
          cards: ['AS', 'AH', 'AD'], // Only 3 cards
          ruleset: 'standard',
        });
      
      expect(response.status).toBe(400);
      expect(response.body).toHaveProperty('error');
    });
    
    it('should return 400 with invalid ruleset', async () => {
      const response = await request(app)
        .post('/v1/bsx/analyze')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          ruleset: 'invalid',
        });
      
      expect(response.status).toBe(400);
      expect(response.body).toHaveProperty('error');
    });
    
    it('should detect foul arrangements', async () => {
      // This test will need to be updated once we have test cases that produce fouls
      // For now, we test that the endpoint handles validation
      const response = await request(app)
        .post('/v1/bsx/analyze')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          ruleset: 'standard',
        });
      
      // Valid arrangement should not be foul
      expect(response.body.foul).toBe(false);
    });
  });
  
  describe('POST /v1/bsx/suggest', () => {
    it('should return 200 with valid card input and top_n', async () => {
      const response = await request(app)
        .post('/v1/bsx/suggest')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          top_n: 5,
        });
      
      expect(response.status).toBe(200);
      expect(response.body).toHaveProperty('top_n');
      expect(Array.isArray(response.body.top_n)).toBe(true);
    });
    
    it('should return 400 with invalid top_n', async () => {
      const response = await request(app)
        .post('/v1/bsx/suggest')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          top_n: 20, // Exceeds max of 10
        });
      
      expect(response.status).toBe(400);
      expect(response.body).toHaveProperty('error');
    });
  });
  
  describe('POST /v1/bsx/simulate', () => {
    it('should return 200 with job_id and queued status', async () => {
      const response = await request(app)
        .post('/v1/bsx/simulate')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          rollouts: 1000,
          players: 4,
        });
      
      expect(response.status).toBe(200);
      expect(response.body).toHaveProperty('job_id');
      expect(response.body).toHaveProperty('status');
      expect(response.body.status).toBe('queued');
    });
    
    it('should return 400 with invalid rollouts', async () => {
      const response = await request(app)
        .post('/v1/bsx/simulate')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          rollouts: 50, // Below minimum of 100
        });
      
      expect(response.status).toBe(400);
      expect(response.body).toHaveProperty('error');
    });
    
    it('should return 400 with invalid players', async () => {
      const response = await request(app)
        .post('/v1/bsx/simulate')
        .send({
          cards: ['AS', 'AH', 'AD', 'AC', 'KS', 'KH', 'KD', 'QS', 'QH', 'JD', 'TC', '9C', '8D'],
          players: 5, // Exceeds max of 4
        });
      
      expect(response.status).toBe(400);
      expect(response.body).toHaveProperty('error');
    });
  });
});

