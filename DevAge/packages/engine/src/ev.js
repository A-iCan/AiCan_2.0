import { scoreHeadsUp } from './score';
import { enumerateArrangements } from './enumerate';
const T_VALUES_95 = {
    1: 12.706,
    2: 4.303,
    3: 3.182,
    4: 2.776,
    5: 2.571,
    6: 2.447,
    7: 2.365,
    8: 2.306,
    9: 2.262,
    10: 2.228,
    11: 2.201,
    12: 2.179,
    13: 2.160,
    14: 2.145,
    15: 2.131,
    16: 2.120,
    17: 2.110,
    18: 2.101,
    19: 2.093,
    20: 2.086,
    21: 2.080,
    22: 2.074,
    23: 2.069,
    24: 2.064,
    25: 2.060,
    26: 2.056,
    27: 2.052,
    28: 2.048,
    29: 2.045,
};
export function getTValue(sampleCount) {
    const df = sampleCount - 1;
    if (df < 1)
        return Infinity;
    if (df < 30) {
        const lookup = T_VALUES_95[df];
        if (lookup)
            return lookup;
    }
    return 1.96;
}
function deckMinus(all, mine) {
    const m = new Map();
    // Group all cards by their string representation
    all.forEach(c => {
        const key = `${c.r}${c.s}`;
        if (!m.has(key))
            m.set(key, []);
        m.get(key).push(c);
    });
    // Remove mine cards
    mine.forEach(c => {
        const key = `${c.r}${c.s}`;
        const arr = m.get(key);
        if (arr && arr.length > 0)
            arr.pop();
    });
    // Flatten remaining cards
    const out = [];
    for (const cards of m.values()) {
        out.push(...cards);
    }
    return out;
}
/**
 * Seeded Random Number Generator (XORshift64)
 * Implements deterministic RNG for reproducible EV experiments
 * Pattern: Google DeepMind AlphaGo (seeded experiments for scientific rigor)
 */
export class SeededRNG {
    state;
    constructor(seed) {
        // Initialize with seed using SplitMix64 to ensure good distribution
        // This prevents adjacent seeds (e.g., 42, 43) from producing similar sequences
        let state = BigInt(seed);
        state = (state ^ (state >> 30n)) * 0xbf58476d1ce4e5b9n;
        state = (state ^ (state >> 27n)) * 0x94d049bb133111ebn;
        state = state ^ (state >> 31n);
        this.state = state | 1n; // Ensure non-zero
    }
    /**
     * Generate next random number in [0, 1)
     * XORshift64 algorithm for fast, high-quality randomness
     */
    next() {
        let x = this.state;
        x ^= x << 13n;
        x ^= x >> 7n;
        x ^= x << 17n;
        this.state = x;
        // Convert to [0, 1) range (use absolute value to handle signed BigInt)
        const absX = x < 0n ? -x : x;
        const MAX_UINT64 = 0xffffffffffffffffn;
        return Number(absX % MAX_UINT64) / Number(MAX_UINT64);
    }
    /**
     * Shuffle array in-place using Fisher-Yates with seeded RNG
     */
    shuffle(array) {
        const arr = [...array]; // Copy to avoid mutation
        for (let i = arr.length - 1; i > 0; i--) {
            const j = Math.floor(this.next() * (i + 1));
            [arr[i], arr[j]] = [arr[j], arr[i]];
        }
        return arr;
    }
}
/**
 * Generate opponent hand samples (with optional seeded RNG for reproducibility)
 * Pattern: DeepMind AlphaGo - deterministic experiments enable scientific comparison
 */
function generateOpponentSamples(all52, myCards, sampleCount, seed) {
    const rng = seed !== undefined ? new SeededRNG(seed) : null;
    const deck = deckMinus(all52, myCards);
    const samples = [];
    for (let i = 0; i < sampleCount; i++) {
        const shuffled = rng ? rng.shuffle(deck) : [...deck].sort(() => Math.random() - 0.5);
        samples.push(shuffled.slice(0, 13));
    }
    return samples;
}
/**
 * Estimate EV with optional deterministic seeding
 * @param my - My arrangement to evaluate
 * @param rules - Scoring rules
 * @param samples - Pre-generated opponent hand samples (legacy API)
 * @param all52 - Full deck (52 cards)
 * @param seed - Optional seed for reproducible experiments (Task 5: DeepMind pattern)
 */
export function estimateEV(my, rules, samples, all52, seed) {
export function estimateEV(my, rules, samples, all52) {
    const vals = [];
    let scoops = 0;
    for (const opp13 of samples) {
        // Opponent chooses best legal by deterministic enumerate (with beam pruning for speed)
        const oppCands = enumerateArrangements(opp13, { backTopK: 50, middleTopK: 50 });
        if (oppCands.length === 0)
            continue; // extremely rare if input valid
        // Opponent maximizes their own score (GTO: maximize opponent's score, not minimize ours)
        // scoreHeadsUp(c, my, rules) returns score from c's perspective (positive if c wins)
        let best = oppCands[0];
        let bestScore = -1e9;
        for (const c of oppCands) {
            const oppScore = scoreHeadsUp(c, my, rules).total; // opponent c scores against my hand
            if (oppScore > bestScore) {
                bestScore = oppScore;
                best = c;
            }
        }
        const res = scoreHeadsUp(my, best, rules);
        vals.push(res.total);
        if (res.scoop === 1)
            scoops++;
    }
    const n = vals.length;
    if (n === 0)
        return { mean: 0, sd: 0, n: 0, pScoop: 0, ci95: [0, 0], convergence: false, seed };
        return { mean: 0, sd: 0, n: 0, pScoop: 0, ci95: [0, 0], convergence: false };
    const mean = vals.reduce((a, b) => a + b, 0) / n;
    // Handle n=1 case: sample standard deviation is undefined, use 0
    const sd = n === 1 ? 0 : Math.sqrt(vals.reduce((a, b) => a + (b - mean) ** 2, 0) / (n - 1));
    const tValue = getTValue(n);
    if (!Number.isFinite(tValue)) {
        return { mean, sd, n, pScoop: scoops / n, ci95: [-Infinity, Infinity], convergence: false, seed };
        return { mean, sd, n, pScoop: scoops / n, ci95: [-Infinity, Infinity], convergence: false };
    }
    const marginOfError = tValue * (sd / Math.sqrt(n));
    const ci95 = [mean - marginOfError, mean + marginOfError];
    // Check convergence: CI width < 0.5 points
    const convergence = (ci95[1] - ci95[0]) < 0.5;
    return { mean, sd, n, pScoop: scoops / n, ci95, convergence, seed };
    return { mean, sd, n, pScoop: scoops / n, ci95, convergence };
}
//# sourceMappingURL=ev.js.map