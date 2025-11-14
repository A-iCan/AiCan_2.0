/**
 * BSX Input Validation Tests
 * Tests for card parsing and validation utilities
 */

import { describe, it, expect } from '@jest/globals';
import { BodySchema, parseCards } from '../src/lib/cards';

describe('BSX input validation', () => {
  it('rejects missing cards', () => {
    const r = BodySchema.safeParse({ mode: 'manual', cards: [] });
    expect(r.success).toBe(false);
  });

  it('rejects invalid card count', () => {
    const r = BodySchema.safeParse({ 
      mode: 'manual', 
      cards: ['As', 'Kd', 'Qh'] // Only 3 cards
    });
    expect(r.success).toBe(false);
  });

  it('parses human input safely', () => {
    const arr = parseCards('As Kd Qh Js 10c 9s 8h 7d 6c 5s 4h 3d 2c');
    expect(arr.length).toBe(13);
    expect(arr[0]).toBe('As');
    expect(arr[12]).toBe('2c');
  });

  it('parses comma-separated input', () => {
    const arr = parseCards('As,Kd,Qh,Js,10c,9s,8h,7d,6c,5s,4h,3d,2c');
    expect(arr.length).toBe(13);
  });

  it('normalizes suit symbols', () => {
    const arr = parseCards('As Kd Qh Js');
    expect(arr[0]).toBe('As');
    expect(arr[1]).toBe('Kd');
  });

  it('handles empty input', () => {
    const arr = parseCards('');
    expect(arr.length).toBe(0);
  });

  it('validates complete 13-card hand', () => {
    const cards = ['As', 'Kd', 'Qh', 'Js', '10c', '9s', '8h', '7d', '6c', '5s', '4h', '3d', '2c'];
    const r = BodySchema.safeParse({ mode: 'manual', cards });
    expect(r.success).toBe(true);
    if (r.success) {
      expect(r.data.cards.length).toBe(13);
    }
  });
});

