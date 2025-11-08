/**
 * Types for Chinese Poker (Binh Xap Sam)
 */

export interface Card {
  suit: string; // '♠', '♥', '♦', '♣'
  rank: string; // 'A', 'K', 'Q', 'J', '10', '9', '8', '7', '6', '5', '4', '3', '2'
}

export interface Hand {
  cards: Card[];
}

export interface Arrangement {
  front: Hand;  // 3 cards
  middle: Hand; // 5 cards
  back: Hand;   // 5 cards
}

