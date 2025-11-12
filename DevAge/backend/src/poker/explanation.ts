import { Card } from './types.js';
import { rank5, rank3 } from './rank.js';

interface HandArrangement {
  back: Card[];
  mid: Card[];
  front: Card[];
  score: number;
}

function getHandDescription(cards: Card[]): string {
  if (cards.length === 5) {
    const rank = rank5(cards);
    return `a ${rank.kind.replace('_', ' ')}`;
  } else {
    const rank = rank3(cards);
    return `a ${rank.kind.replace('_', ' ')}`;
  }
}

export function generateExplanation(hands: HandArrangement[]): string {
  if (hands.length === 0) {
    return 'No valid hand arrangements found.';
  }

  const bestHand = hands[0];
  let explanation = `The best hand to play is to set your back hand with ${getHandDescription(bestHand.back)}, your middle hand with ${getHandDescription(bestHand.mid)}, and your front hand with ${getHandDescription(bestHand.front)}.`;

  if (hands.length > 1) {
    const secondBestHand = hands[1];
    explanation += `\n\nAn alternative is to set your back hand with ${getHandDescription(secondBestHand.back)}, your middle hand with ${getHandDescription(secondBestHand.mid)}, and your front hand with ${getHandDescription(secondBestHand.front)}.`;
    explanation += `\n\nWe recommend the first option because it has a higher expected value.`;
  }

  return explanation;
}
