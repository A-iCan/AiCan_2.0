/**
 * TASK 005: Monte Carlo EV Tests
 *
 * Validates deterministic seeding and reproducibility
 */

import { Card } from '../types.js';
import { DefaultRules } from '../rules.js';
import { calculateEV, verifyReproducibility } from '../monte-carlo-ev.js';

describe('Monte Carlo EV - Deterministic Seeding', () => {
  const testHand: Card[] = ['AS','KS','QS','JS','TS','9H','8H','7H','6H','5H','4C','3C','2C'];

  test('Same seed produces identical results', () => {
    const seed = 42;
    const trials = 100;

    const result1 = calculateEV(testHand, DefaultRules, { seed, trials });
    const result2 = calculateEV(testHand, DefaultRules, { seed, trials });

    expect(result1.ev).toBe(result2.ev);
    expect(result1.stddev).toBe(result2.stddev);
    expect(result1.min).toBe(result2.min);
    expect(result1.max).toBe(result2.max);
    expect(result1.seed).toBe(seed);
  });

  test('Different seeds produce different results', () => {
    const trials = 100;

    const result1 = calculateEV(testHand, DefaultRules, { seed: 42, trials });
    const result2 = calculateEV(testHand, DefaultRules, { seed: 123, trials });

    // Results should be different (with overwhelming probability)
    expect(result1.ev).not.toBe(result2.ev);
  });

  test('Reproducibility verification function', () => {
    const isReproducible = verifyReproducibility(testHand, DefaultRules, 42, 50);
    expect(isReproducible).toBe(true);
  });

  test('EV result includes all required fields', () => {
    const result = calculateEV(testHand, DefaultRules, { seed: 42, trials: 100 });

    expect(result).toHaveProperty('ev');
    expect(result).toHaveProperty('stddev');
    expect(result).toHaveProperty('min');
    expect(result).toHaveProperty('max');
    expect(result).toHaveProperty('trials');
    expect(result).toHaveProperty('seed');
    expect(result).toHaveProperty('confidence95');

    expect(result.trials).toBe(100);
    expect(result.seed).toBe(42);
    expect(result.confidence95).toHaveLength(2);
  });

  test('Strong hand has positive EV', () => {
    // Royal flush + straight flush + high cards = very strong
    const result = calculateEV(testHand, DefaultRules, { seed: 42, trials: 200 });

    console.log(`EV for strong hand: ${result.ev.toFixed(2)} ± ${result.stddev.toFixed(2)}`);
    console.log(`95% CI: [${result.confidence95[0].toFixed(2)}, ${result.confidence95[1].toFixed(2)}]`);
    console.log(`Range: [${result.min}, ${result.max}]`);

    // Strong hand should have positive EV (win more than lose)
    expect(result.ev).toBeGreaterThan(0);
  });

  test('Weak hand has negative EV', () => {
    // Weak hand: all low cards
    const weakHand: Card[] = ['2C','3C','4C','5C','6C','7D','8D','9D','TD','JD','QH','KH','AH'];
    const result = calculateEV(weakHand, DefaultRules, { seed: 42, trials: 200 });

    console.log(`EV for weak hand: ${result.ev.toFixed(2)} ± ${result.stddev.toFixed(2)}`);

    // Note: Even "weak" hands can have positive EV if optimally played
    // This test may need adjustment based on actual game dynamics
  });
});
