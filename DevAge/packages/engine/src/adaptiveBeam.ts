import { Card } from './types';
import { BeamParams } from './enumerate';

/**
 * Adaptive beam search parameter selection
 * Adjusts search breadth based on hand characteristics
 */

function countPairs(cards: Card[]): number {
  const rankCounts = new Map<number, number>();
  cards.forEach(c => rankCounts.set(c.r, (rankCounts.get(c.r) ?? 0) + 1));
  let pairs = 0;
  for (const count of rankCounts.values()) {
    pairs += Math.floor(count / 2);
  }
  return pairs;
}

function hasStraightFlushPotential(cards: Card[]): boolean {
  // Check if we have 5+ cards of the same suit
  const suitCounts = new Map<string, number>();
  cards.forEach(c => suitCounts.set(c.s, (suitCounts.get(c.s) ?? 0) + 1));
  for (const count of suitCounts.values()) {
    if (count >= 5) return true;
  }
  return false;
}

function hasQuads(cards: Card[]): boolean {
  const rankCounts = new Map<number, number>();
  cards.forEach(c => rankCounts.set(c.r, (rankCounts.get(c.r) ?? 0) + 1));
  for (const count of rankCounts.values()) {
    if (count >= 4) return true;
  }
  return false;
}

function hasTrips(cards: Card[]): boolean {
  const rankCounts = new Map<number, number>();
  cards.forEach(c => rankCounts.set(c.r, (rankCounts.get(c.r) ?? 0) + 1));
  for (const count of rankCounts.values()) {
    if (count >= 3) return true;
  }
  return false;
}

/**
 * Determines optimal beam search parameters based on hand characteristics
 *
 * Strategy:
 * - High variance hands (straight flush potential, quads): Explore more (K=200)
 * - Medium complexity (multiple pairs, trips): Standard beam (K=80)
 * - Low variance hands (mostly high cards): Narrow beam (K=30)
 *
 * @param cards - The 13 cards in hand
 * @returns Beam search parameters (backTopK, middleTopK)
 */
export function adaptiveBeam(cards: Card[]): BeamParams {
  if (cards.length !== 13) {
    throw new Error('adaptiveBeam requires exactly 13 cards');
  }

  // Check for high-variance characteristics
  const hasSFPotential = hasStraightFlushPotential(cards);
  const hasQuadsInHand = hasQuads(cards);

  if (hasSFPotential || hasQuadsInHand) {
    // High-variance hand: Explore thoroughly
    // These hands have multiple strong arrangements with significantly different EVs
    return { backTopK: 200, middleTopK: 200 };
  }

  const pairCount = countPairs(cards);
  const hasTripsInHand = hasTrips(cards);

  if (pairCount >= 3 || hasTripsInHand) {
    // Medium complexity: Standard beam
    // Multiple pairing options create moderate branching
    return { backTopK: 80, middleTopK: 80 };
  }

  // Low-variance hand: Narrow beam is sufficient
  // Mostly high cards with few pairing options have obvious arrangements
  return { backTopK: 30, middleTopK: 30 };
}

/**
 * Estimates the complexity of a hand for logging/analytics purposes
 *
 * @param cards - The 13 cards in hand
 * @returns Complexity score (0-100)
 */
export function handComplexity(cards: Card[]): number {
  let score = 0;

  // Base complexity from pairs
  const pairs = countPairs(cards);
  score += pairs * 10; // Each pair adds 10 points

  // Straight flush potential adds significant complexity
  if (hasStraightFlushPotential(cards)) score += 30;

  // Quads add complexity due to royalty considerations
  if (hasQuads(cards)) score += 25;

  // Trips add moderate complexity
  if (hasTrips(cards)) score += 15;

  // Cap at 100
  return Math.min(score, 100);
}
