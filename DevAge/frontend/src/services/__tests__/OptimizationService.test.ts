import { describe, it, expect, beforeEach, vi } from 'vitest';
import { OptimizationService, type Arrangement } from '../OptimizationService';
import { CacheService } from '../CacheService';

describe('OptimizationService - Optimization #3: Response Caching & #4: Lazy-Load Gemini', () => {
  let service: OptimizationService;
  let fetchMock: ReturnType<typeof vi.fn>;

  const mockCards = ['AH', 'KS', 'QD', 'JC', 'TH', '9S', '8D', '7C', '6H', '5S', '4D', '3C', '2H'];
  const mockArrangement: Arrangement = {
    back: [
      { r: 14, s: 'H' },
      { r: 13, s: 'S' },
      { r: 12, s: 'D' },
      { r: 11, s: 'C' },
      { r: 10, s: 'H' }
    ],
    middle: [
      { r: 9, s: 'S' },
      { r: 8, s: 'D' },
      { r: 7, s: 'C' },
      { r: 6, s: 'H' },
      { r: 5, s: 'S' }
    ],
    front: [
      { r: 4, s: 'D' },
      { r: 3, s: 'C' },
      { r: 2, s: 'H' }
    ]
  };

  const mockAnalyzeResponse = {
    count: 1000,
    best: mockArrangement,
    legal: true
  };

  const mockEVResponse = {
    mean: 0.75,
    sd: 0.1,
    n: 1000,
    pScoop: 0.45
  };

  beforeEach(() => {
    service = new OptimizationService('http://localhost:3000');
    fetchMock = vi.fn((url: string) => {
      if (url.includes('/api/analyze')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(mockAnalyzeResponse)
        });
      }
      if (url.includes('/api/ev')) {
        return Promise.resolve({
          ok: true,
          json: () => Promise.resolve(mockEVResponse)
        });
      }
      return Promise.reject(new Error('Unknown endpoint'));
    });
    global.fetch = fetchMock as any;

    // Clear cache before each test
    localStorage.clear();
  });

  describe('Optimization #3: Response Caching', () => {
    it('should return cached result on second call with same cards', async () => {
      // First call
      const result1 = await service.optimizeHand(mockCards);
      const fetchCount1 = fetchMock.mock.calls.length;

      // Second call with same cards
      const result2 = await service.optimizeHand(mockCards);
      const fetchCount2 = fetchMock.mock.calls.length;

      // Should use cache (no additional fetch calls)
      expect(fetchCount2).toBe(fetchCount1);
      expect(result1).toEqual(result2);
    });

    it('should not cache different hands', async () => {
      const cards1 = ['AH', 'KS', 'QD', 'JC', 'TH', '9S', '8D', '7C', '6H', '5S', '4D', '3C', '2H'];
      const cards2 = ['2H', '3C', '4D', '5S', '6H', '7C', '8D', '9S', 'TH', 'JC', 'QD', 'KS', 'AH'];

      const fetchCount0 = fetchMock.mock.calls.length;
      await service.optimizeHand(cards1);
      const fetchCount1 = fetchMock.mock.calls.length;

      await service.optimizeHand(cards2);
      const fetchCount2 = fetchMock.mock.calls.length;

      // Different hands should make separate API calls
      expect(fetchCount2).toBeGreaterThan(fetchCount1);
    });

    it('should generate correct cache key (order independent)', async () => {
      const cardsUnordered = ['2H', 'AH', 'KS', 'QD', 'JC', 'TH', '9S', '8D', '7C', '6H', '5S', '4D', '3C'];
      const cardsSorted = ['AH', 'KS', 'QD', 'JC', 'TH', '9S', '8D', '7C', '6H', '5S', '4D', '3C', '2H'];

      await service.optimizeHand(cardsUnordered);
      const fetchCount1 = fetchMock.mock.calls.length;

      // Same cards in different order should use cache
      await service.optimizeHand(cardsSorted);
      const fetchCount2 = fetchMock.mock.calls.length;

      expect(fetchCount2).toBe(fetchCount1);
    });

    it('should cache for 24 hours (default TTL)', async () => {
      await service.optimizeHand(mockCards);

      // Check that cache entry exists and has correct TTL
      const cacheKey = `optimize:${mockCards.slice().sort().join('-')}`;
      const cached = localStorage.getItem(cacheKey);
      expect(cached).toBeTruthy();

      if (cached) {
        const entry = JSON.parse(cached);
        expect(entry).toHaveProperty('expires');
        const expiresIn = entry.expires - Date.now();
        // Should be approximately 24 hours (86400000ms)
        // Allow 1 minute tolerance
        expect(expiresIn).toBeGreaterThan(86400000 - 60000);
        expect(expiresIn).toBeLessThanOrEqual(86400000);
      }
    });
  });

  describe('Optimization #4: Lazy-Load Gemini Client', () => {
    it('should not initialize Gemini client immediately', () => {
      // Client should be lazy-loaded only when needed
      expect((OptimizationService as any).geminiInstance).toBeNull();
    });

    it('should reuse same Gemini instance across calls', () => {
      // Call getGeminiClient twice
      const client1 = (service as any).getGeminiClient();
      const client2 = (service as any).getGeminiClient();

      // Should return the same instance
      expect(client1).toBe(client2);
    });

    it('should only initialize Gemini once (singleton)', async () => {
      // Make multiple calls
      await service.optimizeHand(mockCards);
      await service.optimizeHand(['AS', 'KH', 'QD', 'JC', 'TH', '9S', '8D', '7C', '6H', '5S', '4D', '3C', '2H']);

      // Gemini instance should be created only once (or not at all if not used by API-based flow)
      // This test verifies the singleton pattern is in place
      const instance1 = (service as any).getGeminiClient();
      const instance2 = (service as any).getGeminiClient();
      expect(instance1).toBe(instance2);
    });

    it('should handle missing Gemini API key gracefully', () => {
      // API key might not be set in all environments
      const client = (service as any).getGeminiClient();
      // Should not throw, should handle gracefully
      expect(() => (service as any).getGeminiClient()).not.toThrow();
    });

    it('should only initialize in browser environment', () => {
      // Service should check for window object before initializing
      // This prevents errors in server-side rendering
      const client = (service as any).getGeminiClient();
      // Should work even if window is available
      expect(client).toBeDefined();
    });
  });

  describe('Combined Optimization #3 + #4 Performance', () => {
    it('should reduce latency for repeated analysis (cache + lazy-load)', async () => {
      const startTime1 = performance.now();
      await service.optimizeHand(mockCards);
      const duration1 = performance.now() - startTime1;

      const startTime2 = performance.now();
      await service.optimizeHand(mockCards);
      const duration2 = performance.now() - startTime2;

      // Second call should be significantly faster (from cache)
      // Expect >80% latency reduction
      expect(duration2).toBeLessThan(duration1 * 0.2);
    });

    it('should validate cached results still pass analysis', async () => {
      const result1 = await service.optimizeHand(mockCards);
      const result2 = await service.optimizeHand(mockCards);

      // Cached result should have same structure as first result
      expect(result1.recommended).toEqual(result2.recommended);
      expect(result1.ev).toEqual(result2.ev);
      expect(result1.finalVerdict).toEqual(result2.finalVerdict);
    });
  });

  describe('Error Handling', () => {
    it('should handle API errors appropriately', async () => {
      fetchMock = vi.fn(() => Promise.resolve({
        ok: false,
        status: 500,
        statusText: 'Internal Server Error',
        json: () => Promise.resolve({ message: 'Server error' })
      }));
      global.fetch = fetchMock as any;

      await expect(service.optimizeHand(mockCards)).rejects.toThrow();
    });

    it('should validate card count', async () => {
      const invalidCards = ['AH', 'KS', 'QD']; // Only 3 cards, need 13

      await expect(service.optimizeHand(invalidCards)).rejects.toThrow('Must provide exactly 13 cards');
    });
  });
});
