// Test EV-based arranger integration
import { rankByEV } from '../src/services/arranger';
import { estimateEV } from '../src/services/simulation';
import type { Card, Candidate } from '../src/domain/types';

describe('EV-Based Arranger Integration', () => {
  const testHand: Card[] = ['AH', 'KH', 'QH', 'JH', 'TH', '9S', '9D', '9C', '7S', '6D', '4C', '3S', '2D'];
  
  test('rankByEV returns ranked candidates with EV', async () => {
    const { best, ranked } = await rankByEV(testHand, 10, 100); // Reduced sims for test speed
    
    expect(ranked.length).toBeGreaterThan(0);
    expect(best).toBeDefined();
    expect((best as any).ev).toBeDefined();
    expect(typeof (best as any).ev).toBe('number');
    expect(best.royalties).toBeGreaterThanOrEqual(0);
    expect(best.foul).toBe(false); // Best should not be foul
    
    // Verify ranking order (best EV first)
    for (let i = 0; i < ranked.length - 1; i++) {
      const currentEV = (ranked[i] as any).ev ?? -Infinity;
      const nextEV = (ranked[i + 1] as any).ev ?? -Infinity;
      expect(currentEV).toBeGreaterThanOrEqual(nextEV);
    }
  }, 30000); // 30s timeout for Monte-Carlo
  
  test('estimateEV returns reasonable EV values', () => {
    const candidate: Candidate = {
      front: { cards: ['AH', 'KH', 'QH'] },
      middle: { cards: ['JH', 'TH', '9S', '9D', '9C'] },
      back: { cards: ['7S', '6D', '4C', '3S', '2D'] },
      foul: false,
      royalties: 0,
      rationale: 'Test candidate'
    };
    
    const ev = estimateEV(candidate, testHand, 500); // Reduced sims for test speed
    
    expect(typeof ev).toBe('number');
    expect(ev).toBeGreaterThan(-100); // Should not be catastrophically negative
    expect(ev).toBeLessThan(100); // Should not be impossibly high
  }, 10000); // 10s timeout
  
  test('rankByEV handles edge cases', async () => {
    // Test with minimal shortlist
    const { best, ranked } = await rankByEV(testHand, 3, 100);
    
    expect(ranked.length).toBeLessThanOrEqual(3);
    expect(best).toBeDefined();
  }, 30000);
});

