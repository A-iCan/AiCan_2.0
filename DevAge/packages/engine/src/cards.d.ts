import { Card, CardStr } from './types';
export declare function parseCard(cs: CardStr): Card;
export declare function parse13(cards: CardStr[]): Card[];
export declare function clone<T>(x: T): T;
export declare function sortRanksDesc(rs: number[]): number[];
/**
 * Generate a random 13-card hand from a standard 52-card deck
 * @returns Array of 13 random cards in string format (e.g., ["AH", "KS", ...])
 */
export declare function generateRandomHand(): CardStr[];
//# sourceMappingURL=cards.d.ts.map