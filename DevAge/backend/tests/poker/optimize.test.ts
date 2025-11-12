import { Card, Rules } from '../../src/poker/types.js';
import { optimize13, OptimizeOptions } from '../../src/poker/optimize.js';
import { DefaultRules } from '../../src/poker/rules.js';
import { calculateExpectedValue } from '../../src/poker/statistics.js';

describe('optimize13', () => {
  it('should return a valid hand arrangement', () => {
    const hand: Card[] = ['AC', 'KC', 'QC', 'JC', 'TC', '9C', '8C', '7C', '6C', '5C', '4C', '3C', '2C'];
    const options: OptimizeOptions = {
      rules: DefaultRules,
      policy: 'max-lex-key',
    };

    const result = optimize13(hand, options);

    expect(result[0].back.length).toBe(5);
    expect(result[0].mid.length).toBe(5);
    expect(result[0].front.length).toBe(3);
  });

  it('should return a better hand with max-ev policy', () => {
    const hand: Card[] = ['AC', 'KC', 'QC', 'JC', 'TC', '9H', '8H', '7H', '6H', '5H', '4S', '3S', '2S'];
    const optionsLex: OptimizeOptions = {
      rules: DefaultRules,
      policy: 'max-lex-key',
      pruneBackTopK: 10,
      pruneMidTopK: 10,
    };
    const optionsEv: OptimizeOptions = {
      rules: DefaultRules,
      policy: 'max-ev',
      numSimulations: 1,
      pruneBackTopK: 10,
      pruneMidTopK: 10,
    };

    const resultLex = optimize13(hand, optionsLex)[0];
    const resultEv = optimize13(hand, optionsEv)[0];

    const evLex = calculateExpectedValue(resultLex.back, resultLex.mid, resultLex.front, DefaultRules, 1);
    const evEv = calculateExpectedValue(resultEv.back, resultEv.mid, resultEv.front, DefaultRules, 1);

    expect(evEv).toBeGreaterThanOrEqual(evLex);
  });
});
