import { Card } from './types';
export declare function isSixPairs(cs: Card[]): boolean;
export declare function isThreeStraights(cs: Card[]): boolean;
/**
 * isThreeFlushes - Rigorous implementation based on partitioning.
 * Checks if the 13 cards can be partitioned into 5-card, 5-card, and 3-card flushes.
 * Handles cases where flushes share the same suit (e.g., 13 Hearts).
 */
export declare function isThreeFlushes(cs: Card[]): boolean;
export declare function isDragon(cs: Card[]): boolean;
//# sourceMappingURL=specials.d.ts.map