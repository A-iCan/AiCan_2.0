import { Card, Rules } from '../../src/poker/types.js';
import { runMonteCarloSimulation } from '../../src/poker/montecarlo.js';
import { DefaultRules } from '../../src/poker/rules.js';

describe('runMonteCarloSimulation', () => {
  it('should return a valid simulation result', () => {
    const myBack: Card[] = ['AC', 'KC', 'QC', 'JC', 'TC'];
    const myMid: Card[] = ['9C', '8C', '7C', '6C', '5C'];
    const myFront: Card[] = ['4C', '3C', '2C'];
    const rules: Rules = DefaultRules;
    const numSimulations = 10;

    const scores = runMonteCarloSimulation(myBack, myMid, myFront, rules, numSimulations);

    expect(scores.length).toBe(numSimulations);
    scores.forEach(score => {
      expect(typeof score).toBe('number');
    });
  });
});
