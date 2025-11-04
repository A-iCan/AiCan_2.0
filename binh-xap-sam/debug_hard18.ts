import { createCard, getAdvice, getHandNumericValue } from './src/lib/blackjack.js';

const player = [createCard('T'), createCard('8')];
const dealer = [createCard('9')];
const rules = { decks: 6, dealerStandsOnSoft17: true, doubleAfterSplit: true, surrender: 'late', shuffleType: 'Shoe' };

console.log('Player cards:', player.map(c => c.rank));
console.log('Player hand value:', getHandNumericValue(player));
console.log('Dealer card:', dealer[0].rank);

const result = getAdvice(player, dealer, 0, rules);
console.log('Result:', result);
console.log('Expected: Hit');
