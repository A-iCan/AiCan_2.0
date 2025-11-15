import { Arrangement, Rules, ScoreBreakdown } from './types';
/**
 * Cache metrics for production monitoring
 * Implements AWS best practices: track hit rate, eviction rate
 */
export declare class CacheMetrics {
    hits: number;
    misses: number;
    evictions: number;
    /**
     * Cache hit rate (percentage of requests served from cache)
     * Target: ≥ 0.40 (AWS recommendation for multi-tier caching)
     */
    hitRate(): number;
    /**
     * Eviction rate (percentage of cache entries evicted)
     * High eviction rate (> 0.10) indicates cache size may need increase
     */
    evictionRate(): number;
    /**
     * Reset metrics (for testing or periodic reporting)
     */
    reset(): void;
    /**
     * Export metrics in Prometheus format
     */
    toPrometheus(): string;
}
/**
 * Get current cache metrics (for monitoring/instrumentation)
 */
export declare function getCacheMetrics(): CacheMetrics;
/**
 * Reset cache and metrics (for testing)
 */
export declare function resetCache(): void;
/**
 * Public function: Score with memoization (Optimization #6)
 * Caches results based on arrangement composition to avoid redundant calculations
 */
export declare function scoreHeadsUp(my: Arrangement, opp: Arrangement, rules: Rules): ScoreBreakdown;
//# sourceMappingURL=score.d.ts.map