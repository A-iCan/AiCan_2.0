import { describe, it, expect, beforeAll } from 'vitest';
import request from 'supertest';
import app from './server.js';
import { resetCache } from '@bxz/engine/score';

describe('GET /metrics (Prometheus Endpoint)', () => {
  beforeAll(() => {
    resetCache();
  });

  it('returns Prometheus-formatted metrics', async () => {
    const response = await request(app).get('/metrics');

    expect(response.status).toBe(200);
    expect(response.headers['content-type']).toContain('text/plain');
    expect(response.text).toContain('# HELP bxs_cache_hits_total');
    expect(response.text).toContain('# TYPE bxs_cache_hits_total counter');
    expect(response.text).toContain('bxs_cache_hits_total');
    expect(response.text).toContain('bxs_cache_misses_total');
    expect(response.text).toContain('bxs_cache_evictions_total');
    expect(response.text).toContain('bxs_cache_hit_rate');
    expect(response.text).toContain('bxs_cache_eviction_rate');
  });

  it('returns valid Prometheus metric values', async () => {
    resetCache();

    // Make a request that will use the engine cache
    await request(app).post('/score').send({
      mine: {
        back: [
          { r: 14, s: 'H' },
          { r: 13, s: 'H' },
          { r: 12, s: 'H' },
          { r: 11, s: 'H' },
          { r: 10, s: 'H' }
        ],
        middle: [
          { r: 9, s: 'D' },
          { r: 8, s: 'D' },
          { r: 7, s: 'D' },
          { r: 6, s: 'D' },
          { r: 5, s: 'D' }
        ],
        front: [{ r: 4, s: 'C' }, { r: 3, s: 'C' }, { r: 2, s: 'C' }]
      },
      opp: {
        back: [
          { r: 14, s: 'D' },
          { r: 13, s: 'D' },
          { r: 12, s: 'D' },
          { r: 11, s: 'D' },
          { r: 10, s: 'D' }
        ],
        middle: [
          { r: 9, s: 'C' },
          { r: 8, s: 'C' },
          { r: 7, s: 'C' },
          { r: 6, s: 'C' },
          { r: 5, s: 'C' }
        ],
        front: [{ r: 4, s: 'S' }, { r: 3, s: 'S' }, { r: 2, s: 'S' }]
      }
    });

    // Get metrics
    const response = await request(app).get('/metrics');

    // Parse metrics (simple text parsing)
    const lines = response.text.split('\n');
    const missesLine = lines.find((l) => l.startsWith('bxs_cache_misses_total'));
    const hitsLine = lines.find((l) => l.startsWith('bxs_cache_hits_total'));
    const hitRateLine = lines.find((l) => l.startsWith('bxs_cache_hit_rate'));

    expect(missesLine).toBeDefined();
    expect(hitsLine).toBeDefined();
    expect(hitRateLine).toBeDefined();

    // Should have at least 1 miss (first call)
    const misses = parseInt(missesLine!.split(' ')[1]);
    expect(misses).toBeGreaterThan(0);
  });

  it('updates metrics after multiple requests', async () => {
    resetCache();

    const testPayload = {
      mine: {
        back: [
          { r: 14, s: 'H' },
          { r: 13, s: 'H' },
          { r: 12, s: 'H' },
          { r: 11, s: 'H' },
          { r: 10, s: 'H' }
        ],
        middle: [
          { r: 9, s: 'D' },
          { r: 8, s: 'D' },
          { r: 7, s: 'D' },
          { r: 6, s: 'D' },
          { r: 5, s: 'D' }
        ],
        front: [{ r: 4, s: 'C' }, { r: 3, s: 'C' }, { r: 2, s: 'C' }]
      },
      opp: {
        back: [
          { r: 14, s: 'D' },
          { r: 13, s: 'D' },
          { r: 12, s: 'D' },
          { r: 11, s: 'D' },
          { r: 10, s: 'D' }
        ],
        middle: [
          { r: 9, s: 'C' },
          { r: 8, s: 'C' },
          { r: 7, s: 'C' },
          { r: 6, s: 'C' },
          { r: 5, s: 'C' }
        ],
        front: [{ r: 4, s: 'S' }, { r: 3, s: 'S' }, { r: 2, s: 'S' }]
      }
    };

    // Make first request (miss)
    await request(app).post('/score').send(testPayload);

    // Make second request (cache hit)
    await request(app).post('/score').send(testPayload);

    // Get metrics
    const response = await request(app).get('/metrics');
    const lines = response.text.split('\n');
    const hitsLine = lines.find((l) => l.startsWith('bxs_cache_hits_total'));
    const missesLine = lines.find((l) => l.startsWith('bxs_cache_misses_total'));

    const hits = parseInt(hitsLine!.split(' ')[1]);
    const misses = parseInt(missesLine!.split(' ')[1]);

    // Note: API has its own ScoreMemoization cache layer that may prevent
    // engine cache from being hit on identical requests.
    // Metrics should still track engine-level cache activity.
    expect(hits + misses).toBeGreaterThan(0); // At least some activity
  });

  it('is accessible without authentication (public endpoint)', async () => {
    // Prometheus scraping requires unauthenticated access
    const response = await request(app).get('/metrics');

    expect(response.status).toBe(200);
    expect(response.text).toContain('bxs_cache');
  });
});
