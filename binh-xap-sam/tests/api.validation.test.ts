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
    expect(res.body).toHaveProperty('message');
  });

  it('400s on empty cards array', async () => {
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards: [] })
      .expect(400);
    
    expect(res.body).toHaveProperty('error');
    expect(res.body.message).toContain('exactly 13 cards');
  });

  it('400s on invalid card count (not 13)', async () => {
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards: ['As', 'Kh', 'Qd'] })
      .expect(400);
    
    expect(res.body).toHaveProperty('error');
    expect(res.body.message).toContain('exactly 13 cards');
  });

  it('400s on duplicate cards', async () => {
    const cards = ['As', 'As', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d'];
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards })
      .expect(400);
    
    expect(res.body).toHaveProperty('error');
    expect(res.body.message).toContain('unique');
  });

  it('400s on invalid card format', async () => {
    const cards = ['INVALID', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h'];
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards })
      .expect(400);
    
    expect(res.body).toHaveProperty('error');
    expect(res.body.message).toContain('tokens like');
  });

  it('200s on valid 13-card input', async () => {
    const cards = ['As', 'Kh', 'Qd', 'Jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h'];
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards })
      .expect(200);
    
    expect(res.body).toHaveProperty('success', true);
    expect(res.body).toHaveProperty('cardCount', 13);
  });

  it('normalizes card case (case-insensitive)', async () => {
    const cards = ['as', 'kh', 'qd', 'jc', '10h', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h'];
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards })
      .expect(200);
    
    expect(res.body).toHaveProperty('success', true);
  });

  it('accepts valid 10 rank format', async () => {
    const cards = ['10h', 'As', 'Kh', 'Qd', 'Jc', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h'];
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards })
      .expect(200);
    
    expect(res.body).toHaveProperty('success', true);
  });

  it('rejects invalid 10 format (T instead of 10)', async () => {
    const cards = ['Th', 'As', 'Kh', 'Qd', 'Jc', '9h', '8s', '7d', '6c', '5c', '4s', '3d', '2h'];
    const res = await request(app)
      .post('/api/v1/analyze')
      .send({ cards })
      .expect(400);
    
    expect(res.body).toHaveProperty('error');
  });
});

