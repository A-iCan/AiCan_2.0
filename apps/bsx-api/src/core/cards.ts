// Card types and utilities
// Authority: Standard Operating Procedure v24.1

export type Suit = "S" | "H" | "D" | "C";
export type Rank = "2"|"3"|"4"|"5"|"6"|"7"|"8"|"9"|"T"|"J"|"Q"|"K"|"A";

export interface Card { rank: Rank; suit: Suit; }

export const RANK_ORDER: Rank[] = ["2","3","4","5","6","7","8","9","T","J","Q","K","A"];
export const rankValue = (r: Rank) => RANK_ORDER.indexOf(r);
export const cardKey = (c: Card) => `${c.rank}${c.suit}`;

