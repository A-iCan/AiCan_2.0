/**
 * Unit tests for feature-flags helpers
 * Uses Jest (ts-jest or equivalent)
 */

import { deterministicBucket, isInRollout, evaluateMonetizationFlags, DEFAULT_FLAGS } from '../../apps/read/lib/feature-flags';

describe('deterministicBucket', () => {
  test('returns 0-99 for string ids', () => {
    const b = deterministicBucket('user@example.com');
    expect(b).toBeGreaterThanOrEqual(0);
    expect(b).toBeLessThan(100);
  });

  test('deterministic for same id', () => {
    const a = deterministicBucket('user-123');
    const b = deterministicBucket('user-123');
    expect(a).toBe(b);
  });
});

describe('isInRollout', () => {
  test('0% rollout always false', () => {
    expect(isInRollout(0, 'any-id')).toBe(false);
  });

  test('100% rollout always true', () => {
    expect(isInRollout(100, 'any-id')).toBe(true);
  });

  test('deterministic assignment stable across calls', () => {
    const user = 'det-user-456';
    const r1 = isInRollout(30, user);
    const r2 = isInRollout(30, user);
    expect(r1).toBe(r2);
  });
});

describe('evaluateMonetizationFlags', () => {
  test('defaults are disabled', () => {
    const res = evaluateMonetizationFlags(DEFAULT_FLAGS, 'u1');
    expect(res.pricingCompareEnabled).toBe(false);
    expect(res.firstSessionDiscountEnabled).toBe(false);
    expect(res.pauseAtCancelEnabled).toBe(false);
  });

  test('when enabled with 100% rollout, returns true', () => {
    const flags = { ...DEFAULT_FLAGS, enable_pricing_compare_table: true, pricing_compare_table_rollout_pct: 100 };
    const res = evaluateMonetizationFlags(flags, 'u1');
    expect(res.pricingCompareEnabled).toBe(true);
  });
});

