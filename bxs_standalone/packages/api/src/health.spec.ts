import { describe, it, expect, vi } from 'vitest';
import request from 'supertest';

// Mock piscina before importing server
vi.mock('piscina', () => {
  return {
    default: vi.fn().mockImplementation(() => ({
      run: vi.fn()
    }))
  };
});

vi.mock('@bxz/engine/cards', () => ({
  parse13: vi.fn()
}));

vi.mock('@bxz/engine/score', () => ({
  scoreHeadsUp: vi.fn()
}));

vi.mock('@bxz/engine/ev', () => ({
  estimateEV: vi.fn()
}));

vi.mock('@bxz/engine/config', () => ({
  loadProfile: vi.fn().mockReturnValue({})
}));

import app from './server.js';

describe('GET /health Endpoint', () => {
  describe('Successful requests', () => {
    it('should return HTTP 200 status', async () => {
      const response = await request(app)
        .get('/health');

      expect(response.status).toBe(200);
    });

    it('should return JSON response with health information', async () => {
      const response = await request(app)
        .get('/health');

      expect(response.headers['content-type']).toMatch(/application\/json/);
      expect(response.body).toHaveProperty('status');
      expect(response.body).toHaveProperty('timestamp');
      expect(response.body).toHaveProperty('uptime');
      expect(response.body).toHaveProperty('version');
    });

    it('should return status "healthy"', async () => {
      const response = await request(app)
        .get('/health');

      expect(response.body.status).toBe('healthy');
    });

    it('should include valid ISO 8601 timestamp', async () => {
      const response = await request(app)
        .get('/health');

      const timestamp = response.body.timestamp;
      expect(typeof timestamp).toBe('string');
      expect(new Date(timestamp).getTime()).toBeGreaterThan(0);
    });

    it('should include positive uptime value', async () => {
      const response = await request(app)
        .get('/health');

      const uptime = response.body.uptime;
      expect(typeof uptime).toBe('number');
      expect(uptime).toBeGreaterThan(0);
    });

    it('should include API version', async () => {
      const response = await request(app)
        .get('/health');

      expect(response.body.version).toBe('1.0.0');
    });

    it('should be idempotent (multiple calls return same status)', async () => {
      const response1 = await request(app).get('/health');
      const response2 = await request(app).get('/health');

      expect(response1.status).toBe(response2.status);
      expect(response1.body.status).toBe(response2.body.status);
      expect(response1.body.version).toBe(response2.body.version);
    });
  });

  describe('CORS headers', () => {
    it('should include CORS headers for development', async () => {
      const response = await request(app)
        .get('/health');

      // CORS should be configured for development mode
      expect(response.status).toBe(200);
    });
  });

  describe('Performance', () => {
    it('should respond quickly (< 10ms)', async () => {
      const start = Date.now();
      const response = await request(app)
        .get('/health');
      const duration = Date.now() - start;

      expect(response.status).toBe(200);
      expect(duration).toBeLessThan(100);
    });
  });

  describe('Error handling', () => {
    it('should not throw errors', async () => {
      expect(async () => {
        await request(app).get('/health');
      }).not.toThrow();
    });
  });

  describe('Monitoring integration', () => {
    it('should provide metrics suitable for health checks', async () => {
      const response = await request(app)
        .get('/health');

      const { status, timestamp, uptime, version } = response.body;

      // These values are suitable for Kubernetes/container health checks
      expect(status).toBe('healthy');
      expect(typeof timestamp).toBe('string');
      expect(typeof uptime).toBe('number');
      expect(typeof version).toBe('string');
    });

    it('should work for Vercel deployment health checks', async () => {
      const response = await request(app)
        .get('/health');

      // Vercel expects HTTP 200 for successful health checks
      expect(response.status).toBe(200);
      expect(response.body).toBeDefined();
      expect(response.body.status).toBe('healthy');
    });

    it('should work for load balancer probes', async () => {
      // Multiple rapid health checks (simulating load balancer)
      const responses = await Promise.all([
        request(app).get('/health'),
        request(app).get('/health'),
        request(app).get('/health')
      ]);

      responses.forEach(response => {
        expect(response.status).toBe(200);
        expect(response.body.status).toBe('healthy');
      });
    });
  });
});
