import { Card, Rules } from './types.js';
import { royalties } from './score.js';
import { runMonteCarloSimulation } from './montecarlo.js';

export function calculateExpectedValue(
  myBack: Card[],
  myMid: Card[],
  myFront: Card[],
  rules: Rules,
  numSimulations: number = 1000
): number {
  const scores = runMonteCarloSimulation(myBack, myMid, myFront, rules, numSimulations);
  const sum = scores.reduce((acc, score) => acc + score, 0);
  return sum / scores.length;
}
