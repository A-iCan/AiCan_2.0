import { Card, Rules } from '../../src/poker/types.js';
import { calculateExpectedValue } from '../../src/poker/statistics.js';
import { DefaultRules } from '../../src/poker/rules.js';

describe('calculateExpectedValue', () => {
  it('should return a valid expected value', () => {
    const myBack: Card[] = ['AC', 'KC', 'QC', 'JC', 'TC'];
    const myMid: Card[] = ['9C', '8C', '7C', '6C', '5C'];
    const myFront: Card[] = ['4C', '3C', '2C'];
    const rules: Rules = DefaultRules;
    const numSimulations = 10;

    const expectedValue = calculateExpectedValue(myBack, myMid, myFront, rules, numSimulations);

    expect(typeof expectedValue).toBe('number');
    // A royal flush back, straight flush middle, and 3-card straight flush front should have a high EV
    expect(expectedValue).toBeGreaterThan(0);
  });
});
