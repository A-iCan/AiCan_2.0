import { generateExplanation } from '../../src/poker/explanation.js';

describe('generateExplanation', () => {
  it('should return a valid explanation', () => {
    const hands = [
      {
        back: ['AC', 'KC', 'QC', 'JC', 'TC'],
        mid: ['9C', '8C', '7C', '6C', '5C'],
        front: ['4C', '3C', '2C'],
        score: 100,
      },
      {
        back: ['AS', 'KS', 'QS', 'JS', 'TS'],
        mid: ['9S', '8S', '7S', '6S', '5S'],
        front: ['4S', '3S', '2S'],
        score: 90,
      },
    ] as any;

    const explanation = generateExplanation(hands);

    expect(explanation).toContain('The best hand to play is to set your back hand with a straight flush');
    expect(explanation).toContain('An alternative is to set your back hand with a straight flush');
  });
});
