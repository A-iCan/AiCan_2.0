import request from 'supertest';
import express from 'express';
import { validateAnalyze } from '../api/validation';

const app = express();
app.use(express.json());
app.post('/api/v1/analyze', validateAnalyze, (req, res) => {
  const { cards } = req.body;
  res.json({ success: true, cardCount: cards.length });
});

describe('API Validation Tests', () => {
  it('400s on missing cards', async () => {
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({})
      .expect(400);
    
    expect(res.body).toHaveProperty('error');
    expect(res.body.error).toBe('Invalid request');
  });

  it('400s on empty cards array', async () => {
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards: [] })
      .expect(400);
    
    expect(res.body).toHaveProperty('error');
  });

  it('400s on invalid card count (not 13)', async () => {
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards: ['AS', 'KS', 'QS'] })
      .expect(400);
    
    expect(res.body).toHaveProperty('error');
  });

  it('400s on duplicate cards', async () => {
    const cards = ['AS', 'AS', 'KS', 'QS', 'JS', 'TS', '9H', '8D', '7C', '6S', '5H', '4D', '3C'];
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards })
      .expect(400);
    
    expect(res.body).toHaveProperty('error');
  });

  it('400s on invalid card format', async () => {
    const cards = ['INVALID', 'KS', 'QS', 'JS', 'TS', '9H', '8D', '7C', '6S', '5H', '4D', '3C', '2S'];
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards })
      .expect(400);
    
    expect(res.body).toHaveProperty('error');
  });

  it('200s on valid 13-card input', async () => {
    const cards = ['AS', 'KS', 'QS', 'JS', 'TS', '9H', '8D', '7C', '6S', '5H', '4D', '3C', '2S'];
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards })
      .expect(200);
    
    expect(res.body).toHaveProperty('success', true);
    expect(res.body).toHaveProperty('cardCount', 13);
  });

  it('normalizes card case (case-insensitive)', async () => {
    const cards = ['as', 'ks', 'qs', 'js', 'ts', '9h', '8d', '7c', '6s', '5h', '4d', '3c', '2s'];
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards })
      .expect(200);
    
    expect(res.body).toHaveProperty('success', true);
  });
});

