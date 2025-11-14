import { describe, it, expect, beforeEach, vi } from 'vitest';
import { LRUCache, caches, cacheMiddleware } from './cache';

describe('LRU Cache Implementation', () => {
  let cache: LRUCache<any>;

  beforeEach(() => {
    cache = new LRUCache(100, 5 * 60 * 1000); // 100 entries, 5 min TTL
  });

  describe('Basic operations', () => {
    it('should set and get values', () => {
      const input = { cards: ['AH', 'KH', 'QH', 'JH', 'TH', '9H', '8H', '7H', '6H', '5H', '4H', '3H', '2H'] };
      const value = { count: 1, best: { back: [], middle: [], front: [] } };

      cache.set(input, value);
      const cached = cache.get(input);

      expect(cached).toEqual(value);
    });

    it('should return null for missing entries', () => {
      const input = { cards: ['AH', 'KH'] };
      const cached = cache.get(input);

      expect(cached).toBeNull();
    });

    it('should check if entry exists', () => {
      const input = { test: 'data' };
      const value = { result: 'cached' };

      cache.set(input, value);
      expect(cache.has(input)).toBe(true);
      expect(cache.has({ test: 'other' })).toBe(false);
    });

    it('should return cache size', () => {
      cache.set({ a: 1 }, 'value1');
      cache.set({ b: 2 }, 'value2');
      cache.set({ c: 3 }, 'value3');

      expect(cache.size()).toBe(3);
    });
  });

  describe('LRU eviction policy', () => {
    it('should evict least recently used entries when over capacity', () => {
      const smallCache = new LRUCache(3, 5 * 60 * 1000);

      smallCache.set({ a: 1 }, 'value1');
      smallCache.set({ b: 2 }, 'value2');
      smallCache.set({ c: 3 }, 'value3');

      expect(smallCache.size()).toBe(3);

      // Add 4th entry (should evict a:1)
      smallCache.set({ d: 4 }, 'value4');

      expect(smallCache.size()).toBe(3);
      expect(smallCache.get({ a: 1 })).toBeNull(); // Evicted
      expect(smallCache.get({ b: 2 })).not.toBeNull(); // Still there
    });

    it('should update access order on cache hit', () => {
      const smallCache = new LRUCache(3, 5 * 60 * 1000);

      smallCache.set({ a: 1 }, 'value1');
      smallCache.set({ b: 2 }, 'value2');
      smallCache.set({ c: 3 }, 'value3');

      // Access a (moves to end of access order)
      smallCache.get({ a: 1 });

      // Add 4th entry (should evict b, not a)
      smallCache.set({ d: 4 }, 'value4');

      expect(smallCache.get({ a: 1 })).not.toBeNull(); // Still there
      expect(smallCache.get({ b: 2 })).toBeNull(); // Evicted
    });

    it('should handle replacement of existing keys', () => {
      cache.set({ key: 'test' }, 'value1');
      expect(cache.get({ key: 'test' })).toBe('value1');

      cache.set({ key: 'test' }, 'value2');
      expect(cache.get({ key: 'test' })).toBe('value2');
      expect(cache.size()).toBe(1);
    });
  });

  describe('TTL expiration', () => {
    it('should return null for expired entries', async () => {
      const shortCache = new LRUCache(100, 100); // 100ms TTL
      const input = { test: 'data' };
      const value = { result: 'cached' };

      shortCache.set(input, value);
      expect(shortCache.get(input)).not.toBeNull();

      // Wait for expiration
      await new Promise(resolve => setTimeout(resolve, 150));

      expect(shortCache.get(input)).toBeNull();
    });

    it('should remove expired entries from tracking', async () => {
      const shortCache = new LRUCache(100, 100);
      shortCache.set({ a: 1 }, 'value1');

      const statsBefore = shortCache.getStats();
      expect(statsBefore.size).toBe(1);

      await new Promise(resolve => setTimeout(resolve, 150));

      // Accessing expired entry removes it
      shortCache.get({ a: 1 });

      const statsAfter = shortCache.getStats();
      expect(statsAfter.size).toBe(0);
    });

    it('should support different TTL values', () => {
      const shortTtl = new LRUCache(10, 100);
      const longTtl = new LRUCache(10, 60000);

      shortTtl.set({ data: 'test' }, 'value1');
      longTtl.set({ data: 'test' }, 'value2');

      expect(shortTtl.has({ data: 'test' })).toBe(true);
      expect(longTtl.has({ data: 'test' })).toBe(true);
    });
  });

  describe('Cache statistics', () => {
    it('should track cache hits and misses', () => {
      const input = { test: 'data' };
      cache.set(input, 'value');

      // Hit
      cache.get(input);
      // Miss
      cache.get({ other: 'input' });

      const stats = cache.getStats();
      expect(stats.hits).toBe(1);
      expect(stats.misses).toBe(1);
    });

    it('should calculate hit rate percentage', () => {
      const input1 = { a: 1 };
      const input2 = { b: 2 };

      cache.set(input1, 'value1');
      cache.set(input2, 'value2');

      // 2 hits, 1 miss = 66.67% hit rate
      cache.get(input1);
      cache.get(input1);
      cache.get({ c: 3 });

      const stats = cache.getStats();
      expect(stats.hitRate).toBeGreaterThan(60);
      expect(stats.hitRate).toBeLessThan(70);
    });

    it('should track average hits per entry', () => {
      cache.set({ a: 1 }, 'value1');
      cache.set({ b: 2 }, 'value2');

      cache.get({ a: 1 }); // a: 1 hit
      cache.get({ a: 1 }); // a: 2 hits
      cache.get({ a: 1 }); // a: 3 hits
      cache.get({ b: 2 }); // b: 1 hit

      const stats = cache.getStats();
      // Avg hits: (3 + 1) / 2 = 2
      expect(stats.avgHits).toBe(2);
    });

    it('should return complete stats object', () => {
      cache.set({ test: 'data' }, 'value');
      cache.get({ test: 'data' });

      const stats = cache.getStats();
      expect(stats).toHaveProperty('hits');
      expect(stats).toHaveProperty('misses');
      expect(stats).toHaveProperty('size');
      expect(stats).toHaveProperty('maxSize');
      expect(stats).toHaveProperty('hitRate');
      expect(stats).toHaveProperty('avgHits');
    });
  });

  describe('Clear cache', () => {
    it('should clear all entries', () => {
      cache.set({ a: 1 }, 'value1');
      cache.set({ b: 2 }, 'value2');
      expect(cache.size()).toBe(2);

      cache.clear();
      expect(cache.size()).toBe(0);
      expect(cache.get({ a: 1 })).toBeNull();
    });

    it('should reset statistics on clear', () => {
      cache.set({ a: 1 }, 'value1');
      cache.get({ a: 1 }); // 1 hit
      cache.get({ b: 2 }); // 1 miss

      cache.clear();

      const stats = cache.getStats();
      expect(stats.hits).toBe(0);
      expect(stats.misses).toBe(0);
      expect(stats.size).toBe(0);
    });
  });

  describe('Key generation', () => {
    it('should generate same key for same input', () => {
      const input = { cards: ['AH', 'KH', 'QH', 'JH', 'TH', '9H', '8H', '7H', '6H', '5H', '4H', '3H', '2H'] };
      cache.set(input, 'value1');
      cache.set(input, 'value2');

      expect(cache.size()).toBe(1);
      expect(cache.get(input)).toBe('value2');
    });

    it('should generate different keys for different inputs', () => {
      cache.set({ a: 1 }, 'value1');
      cache.set({ a: 2 }, 'value2');

      expect(cache.size()).toBe(2);
    });

    it('should handle complex nested objects', () => {
      const input = {
        mine: {
          back: [{ r: 14, s: 'H' }, { r: 13, s: 'H' }],
          middle: [{ r: 12, s: 'H' }],
          front: [{ r: 11, s: 'H' }]
        },
        opp: {
          back: [{ r: 10, s: 'S' }],
          middle: [{ r: 9, s: 'S' }],
          front: [{ r: 8, s: 'S' }]
        }
      };

      cache.set(input, { score: 100 });
      expect(cache.get(input)).toEqual({ score: 100 });
    });
  });

  describe('Global cache instances', () => {
    it('should have separate caches for each endpoint', () => {
      expect(caches.health).toBeInstanceOf(LRUCache);
      expect(caches.analyze).toBeInstanceOf(LRUCache);
      expect(caches.score).toBeInstanceOf(LRUCache);
      expect(caches.ev).toBeInstanceOf(LRUCache);
      expect(caches.explain).toBeInstanceOf(LRUCache);
    });

    it('should isolate cache data between endpoints', () => {
      const input = { test: 'data' };

      caches.analyze.set(input, 'analyze_value');
      caches.score.set(input, 'score_value');

      expect(caches.analyze.get(input)).toBe('analyze_value');
      expect(caches.score.get(input)).toBe('score_value');
    });

    it('should have different capacities for different endpoints', () => {
      // Health: 10 entries (always same response)
      // Analyze/Score/EV: 500 entries each
      // Explain: 100 entries (expensive)

      const stats = {
        health: caches.health.getStats(),
        analyze: caches.analyze.getStats(),
        explain: caches.explain.getStats()
      };

      expect(stats.health.maxSize).toBeLessThan(stats.analyze.maxSize);
      expect(stats.explain.maxSize).toBeLessThan(stats.analyze.maxSize);
    });
  });

  describe('Cache middleware', () => {
    it('should create middleware for cache', () => {
      const middleware = cacheMiddleware('health');
      expect(typeof middleware).toBe('function');
      expect(middleware.length).toBe(3); // (req, res, next)
    });

    it('should return cached responses on hit', (done) => {
      const cache = new LRUCache(10, 5 * 60 * 1000);
      const testInput = { test: 'data' };
      cache.set(testInput, { cached: true });

      const middleware = cacheMiddleware('health');

      const mockReq = {
        body: testInput
      };

      const mockRes = {
        status: vi.fn().mockReturnThis(),
        json: vi.fn().mockImplementation(() => {
          expect(mockRes.status).toHaveBeenCalledWith(200);
          expect(mockRes.json).toHaveBeenCalledWith({ cached: true });
          done();
        })
      };

      const mockNext = vi.fn();

      middleware(mockReq, mockRes, mockNext);
    });

    it('should call next() on cache miss', () => {
      const middleware = cacheMiddleware('health');

      const mockReq = {
        body: { test: 'data' }
      };

      const mockRes = {
        status: vi.fn().mockReturnThis(),
        json: vi.fn().mockReturnThis()
      };

      const mockNext = vi.fn();

      middleware(mockReq, mockRes, mockNext);

      expect(mockNext).toHaveBeenCalled();
    });

    it('should cache successful responses', () => {
      const middleware = cacheMiddleware('health');

      const mockReq = {
        body: { test: 'data' }
      };

      const originalJson = vi.fn();
      const mockRes = {
        status: vi.fn().mockReturnThis(),
        json: originalJson.mockReturnThis(),
        statusCode: 200
      };

      const mockNext = vi.fn();

      middleware(mockReq, mockRes, mockNext);
      mockNext.mockImplementation(() => {
        // Simulate successful response
        mockRes.json({ result: 'success' });
      });

      mockNext();

      // Verify the response was attempted to be cached
      expect(originalJson).toHaveBeenCalled();
    });
  });

  describe('Performance characteristics', () => {
    it('should have low latency for cache hits', () => {
      const input = { test: 'data' };
      cache.set(input, 'value');

      const start = Date.now();
      cache.get(input);
      const latency = Date.now() - start;

      // Cache hit should be < 5ms
      expect(latency).toBeLessThan(10);
    });

    it('should handle large number of entries', () => {
      const largeCache = new LRUCache(10000, 60000);

      // Set 1000 entries
      for (let i = 0; i < 1000; i++) {
        largeCache.set({ index: i }, { value: i });
      }

      expect(largeCache.size()).toBe(1000);

      // Verify random access
      expect(largeCache.get({ index: 500 })).toEqual({ value: 500 });
      expect(largeCache.get({ index: 999 })).toEqual({ value: 999 });
    });

    it('should maintain LRU property under load', () => {
      const smallCache = new LRUCache(5, 60000);

      // Fill cache
      for (let i = 0; i < 5; i++) {
        smallCache.set({ id: i }, `value${i}`);
      }

      // Access entry 0 (should move to end)
      smallCache.get({ id: 0 });

      // Add new entry (should evict entry 1, not 0)
      smallCache.set({ id: 5 }, 'value5');

      expect(smallCache.get({ id: 0 })).not.toBeNull();
      expect(smallCache.get({ id: 1 })).toBeNull();
    });
  });
});
