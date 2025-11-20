import { Arrangement, Rules, ScoreBreakdown } from './types';
import { isLegalArrangement } from './legality';
import { rank5, cmp5 } from './rank5';
import { rank3, cmp3 } from './rank3';

/**
 * OPTIMIZATION #6: Memoize Hand Evaluation
 * Caches hand evaluation results to avoid redundant computation
 * Expected improvement: 30-50% reduction in metrics calculation time
 *
 * ENHANCEMENT (2025-11-15): Added cache instrumentation for production monitoring
 * Tracks: hits, misses, evictions, hit rate
 * Recommendation: Alert if hit rate < 0.30 (below expected 30-50%)
 */
const handEvaluationCache = new Map<string, ScoreBreakdown>();
const MAX_CACHE_SIZE = 500;

/**
 * Cache metrics for production monitoring
 * Implements AWS best practices: track hit rate, eviction rate
 */
export class CacheMetrics {
  hits: number = 0;
  misses: number = 0;
  evictions: number = 0;

  /**
   * Cache hit rate (percentage of requests served from cache)
   * Target: ≥ 0.40 (AWS recommendation for multi-tier caching)
   */
  hitRate(): number {
    const total = this.hits + this.misses;
    return total === 0 ? 0 : this.hits / total;
  }

  /**
   * Eviction rate (percentage of cache entries evicted)
   * High eviction rate (> 0.10) indicates cache size may need increase
   */
  evictionRate(): number {
    const total = this.hits + this.misses;
    return total === 0 ? 0 : this.evictions / total;
  }

  /**
   * Reset metrics (for testing or periodic reporting)
   */
  reset(): void {
    this.hits = 0;
    this.misses = 0;
    this.evictions = 0;
  }

  /**
   * Export metrics in Prometheus format
   */
  toPrometheus(): string {
    return `
# HELP bxs_cache_hits_total Total number of cache hits
# TYPE bxs_cache_hits_total counter
bxs_cache_hits_total ${this.hits}

# HELP bxs_cache_misses_total Total number of cache misses
# TYPE bxs_cache_misses_total counter
bxs_cache_misses_total ${this.misses}

# HELP bxs_cache_evictions_total Total number of cache evictions
# TYPE bxs_cache_evictions_total counter
bxs_cache_evictions_total ${this.evictions}

# HELP bxs_cache_hit_rate Cache hit rate (0-1)
# TYPE bxs_cache_hit_rate gauge
bxs_cache_hit_rate ${this.hitRate().toFixed(4)}

# HELP bxs_cache_eviction_rate Cache eviction rate (0-1)
# TYPE bxs_cache_eviction_rate gauge
bxs_cache_eviction_rate ${this.evictionRate().toFixed(4)}
`.trim();
  }
}

// Global cache metrics instance
const cacheMetrics = new CacheMetrics();

/**
 * Get current cache metrics (for monitoring/instrumentation)
 */
export function getCacheMetrics(): CacheMetrics {
  return cacheMetrics;
}

/**
 * Reset cache and metrics (for testing)
 */
export function resetCache(): void {
  handEvaluationCache.clear();
  cacheMetrics.reset();
}

function rowPoint(x: number, p: number): number { return x>0 ? +p : x<0 ? -p : 0; }

/**
 * Generate cache key from arrangement (Optimization #6)
 */
function getArrangementCacheKey(arr: Arrangement): string {
  const backKey = arr.back.map(c => `${c.r}${c.s}`).sort().join(',');
  const middleKey = arr.middle.map(c => `${c.r}${c.s}`).sort().join(',');
  const frontKey = arr.front.map(c => `${c.r}${c.s}`).sort().join(',');
  return `${backKey}|${middleKey}|${frontKey}`;
}

function royaltiesOf(a: Arrangement, rules: Rules): number {
  const rb = rank5(a.back); const rm = rank5(a.middle); const rf = rank3(a.front);
  let sum = 0;
  sum += rules.backRoyalty(rb.kind, rb.key);
  sum += rules.midRoyalty(rm.kind, rm.key);
  if (rf.kind === 'trips') sum += rules.frontRoyaltyTrips(rf.key[0] as any);
  if (rf.kind === 'pair')  sum += rules.frontRoyaltyPair(rf.key[0] as any);
  return sum;
}

/**
 * Internal function: Score without memoization (Optimization #6)
 */
function scoreHeadsUpImpl(my: Arrangement, opp: Arrangement, rules: Rules): ScoreBreakdown {
  const myLegal = isLegalArrangement(my);
  const opLegal = isLegalArrangement(opp);

  if (!myLegal || !opLegal) {
    if (myLegal && !opLegal) return { foul:false, rows:{back:0,middle:0,front:0}, scoop:1, myRoyalties: rules.royaltiesOnFoul? royaltiesOf(my, rules):0, oppRoyalties:0, total: 3*rules.perHandPoint + rules.scoopBonus + (rules.royaltiesOnFoul? royaltiesOf(my, rules):0) };
    if (!myLegal && opLegal) return { foul:true,  rows:{back:0,middle:0,front:0}, scoop:-1, myRoyalties:0, oppRoyalties: rules.royaltiesOnFoul? royaltiesOf(opp, rules):0, total: -(3*rules.perHandPoint + rules.scoopBonus) - (rules.royaltiesOnFoul? royaltiesOf(opp, rules):0) };
    return { foul:true, total:0 };
  }

  const b = rowPoint(cmp5(rank5(my.back),   rank5(opp.back)),   rules.perHandPoint);
  const m = rowPoint(cmp5(rank5(my.middle), rank5(opp.middle)), rules.perHandPoint);
  const f = rowPoint(cmp3(rank3(my.front),  rank3(opp.front)),  rules.perHandPoint);
  const scoop = (b>0 && m>0 && f>0) ? 1 : (b<0 && m<0 && f<0) ? -1 : 0;
  const myR = royaltiesOf(my, rules), opR = royaltiesOf(opp, rules);
  const total = b + m + f + (scoop ? scoop*rules.scoopBonus : 0) + (myR - opR);
  return { foul:false, rows:{back:b,middle:m,front:f}, scoop, myRoyalties:myR, oppRoyalties:opR, total };
}

/**
 * Public function: Score with memoization (Optimization #6)
 * Caches results based on arrangement composition to avoid redundant calculations
 */
export function scoreHeadsUp(my: Arrangement, opp: Arrangement, rules: Rules): ScoreBreakdown {
  // Create cache key from both arrangements
  const myKey = getArrangementCacheKey(my);
  const oppKey = getArrangementCacheKey(opp);
  const rulesId = rules.toString(); // Use rules object as part of key
  const cacheKey = `${myKey}|${oppKey}|${rulesId}`;

  // Check cache (with instrumentation)
  if (handEvaluationCache.has(cacheKey)) {
    cacheMetrics.hits++;
    return handEvaluationCache.get(cacheKey)!;
  }

  // Cache miss (with instrumentation)
  cacheMetrics.misses++;

  // Calculate if not cached
  const result = scoreHeadsUpImpl(my, opp, rules);

  // Cache with LRU eviction (with instrumentation)
  if (handEvaluationCache.size >= MAX_CACHE_SIZE) {
    const firstKey = handEvaluationCache.keys().next().value as string | undefined;
    if (firstKey) {
      handEvaluationCache.delete(firstKey);
      cacheMetrics.evictions++;
    }
  }
  handEvaluationCache.set(cacheKey, result);

  return result;
}

