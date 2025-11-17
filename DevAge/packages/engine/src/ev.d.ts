import { Arrangement, Card, Rules } from './types';
export declare function getTValue(sampleCount: number): number;
/**
 * Seeded Random Number Generator (XORshift64)
 * Implements deterministic RNG for reproducible EV experiments
 * Pattern: Google DeepMind AlphaGo (seeded experiments for scientific rigor)
 */
export declare class SeededRNG {
    private state;
    constructor(seed: number);
    /**
     * Generate next random number in [0, 1)
     * XORshift64 algorithm for fast, high-quality randomness
     */
    next(): number;
    /**
     * Shuffle array in-place using Fisher-Yates with seeded RNG
     */
    shuffle<T>(array: T[]): T[];
}
/**
 * Estimate EV with optional deterministic seeding
 * @param my - My arrangement to evaluate
 * @param rules - Scoring rules
 * @param samples - Pre-generated opponent hand samples (legacy API)
 * @param all52 - Full deck (52 cards)
 * @param seed - Optional seed for reproducible experiments (Task 5: DeepMind pattern)
 */
export declare function estimateEV(my: Arrangement, rules: Rules, samples: Card[][], all52: Card[], seed?: number): EVResult;
//# sourceMappingURL=ev.d.ts.map