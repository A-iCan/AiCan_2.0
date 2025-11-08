import request from 'supertest';
import app from '../src/app';

describe('BSX API', () => {
  it('arrange rejects invalid length', async () => {
    const res = await request(app).post('/api/v1/arrange').send({ cards: ['AS'] });
    expect(res.status).toBe(400);
  });

  it('arrange returns candidates', async () => {
    const thirteen = ['AS','KS','QS','JS','TS','9S','8S','7S','6S','5S','4S','3S','2S'];
    const res = await request(app).post('/api/v1/arrange').send({ cards: thirteen, k: 3 });
    expect(res.status).toBe(200);
    expect(Array.isArray(res.body.candidates)).toBe(true);
  });

  it('simulate returns EV stats', async () => {
    const thirteen = ['AS','KS','QS','JS','TS','9S','8S','7S','6S','5S','4S','3S','2S'];
    const { body } = await request(app).post('/api/v1/arrange').send({ cards: thirteen, k: 1 });
    const candidate = body.candidates[0];
    const sim = await request(app).post('/api/v1/simulate').send({ arrangement: candidate, rollouts: 500 });
    expect(sim.status).toBe(200);
    expect(typeof sim.body.ev).toBe('number');
  });
});

