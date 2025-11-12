import { Card, Rules } from './types.js';
import { scoreVsOpponent } from './score.js';
import { optimize13 } from './optimize.js';

const DECK: Card[] = [
  '2C', '3C', '4C', '5C', '6C', '7C', '8C', '9C', 'TC', 'JC', 'QC', 'KC', 'AC',
  '2D', '3D', '4D', '5D', '6D', '7D', '8D', '9D', 'TD', 'JD', 'QD', 'KD', 'AD',
  '2H', '3H', '4H', '5H', '6H', '7H', '8H', '9H', 'TH', 'JH', 'QH', 'KH', 'AH',
  '2S', '3S', '4S', '5S', '6S', '7S', '8S', '9S', 'TS', 'JS', 'QS', 'KS', 'AS',
];

function getRandomHand(usedCards: Card[]): Card[] {
  const remainingCards = DECK.filter(c => !usedCards.includes(c));
  const hand: Card[] = [];
  for (let i = 0; i < 13; i++) {
    const randomIndex = Math.floor(Math.random() * remainingCards.length);
    hand.push(remainingCards.splice(randomIndex, 1)[0]);
  }
  return hand;
}

export function runMonteCarloSimulation(
  myBack: Card[],
  myMid: Card[],
  myFront: Card[],
  rules: Rules,
  numSimulations: number = 1000
): number[] {
  const scores: number[] = [];
  const myCards = [...myBack, ...myMid, ...myFront];

  for (let i = 0; i < numSimulations; i++) {
    const opponentHand = getRandomHand(myCards);
    const bestOpponentHand = optimize13(opponentHand, { rules, policy: 'max-lex-key' })[0];
    const { back: oppBack, mid: oppMid, front: oppFront } = bestOpponentHand;
    const score = scoreVsOpponent(myBack, myMid, myFront, oppBack, oppMid, oppFront, rules);
    scores.push(score);
  }

  return scores;
}
