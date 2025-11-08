// Card domain types and validation
// Authority: Standard Operating Procedure v24.1

export type Suit = "S"|"H"|"D"|"C";
export type Rank = "2"|"3"|"4"|"5"|"6"|"7"|"8"|"9"|"T"|"J"|"Q"|"K"|"A";
export type Card = `${Rank}${Suit}`;
export type Hand13 = Card[];

export function isDistinct13(cards: Hand13): boolean {
  if (cards.length !== 13) return false;
  const s = new Set(cards);
  return s.size === 13 && [...s].every(c => /^[2-9TJQKA][SHDC]$/.test(c));
}

