export type Rank = 'A' | '2' | '3' | '4' | '5' | '6' | '7' | '8' | '9' | 'T' | 'J' | 'Q' | 'K';

export interface Card {
  rank: Rank;
  value: number; // A=11, T/J/Q/K=10, else numeric
}

export interface GameRules {
  decks: number;
  dealerStandsOnSoft17: boolean;
  doubleAfterSplit: boolean;
  surrender: 'late' | 'none';
  shuffleType: 'Shoe' | 'CSM';
}

export function createCard(rank: Rank): Card {
  let value = 10; // Default for face cards
  if (rank === 'A') value = 11;
  else if (['2', '3', '4', '5', '6', '7', '8', '9'].includes(rank)) {
    value = parseInt(rank, 10);
  }
  return { rank, value };
}
