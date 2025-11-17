import express from 'express';
import cors from 'cors';
import Piscina from 'piscina';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { parse13 } from '@bxz/engine/cards';
import { scoreHeadsUp } from '@bxz/engine/score';
import { estimateEV } from '@bxz/engine/ev';
import { ClosedFaceBaseline } from '@bxz/engine/royalties';
import { Arrangement, Card } from '@bxz/engine/types';
import rateLimit from 'express-rate-limit';
import { caches, cacheMiddleware } from './cache.js';
import GeminiService from './gemini-service.js';
import ScoreMemoization from './score-memoization.js';
import { logger } from './logger.js';
import {
  requestContextMiddleware,
  errorHandlerMiddleware,
  markCachedResponse,
  validateRequestSize,
  validateContentType
} from './middleware.js';
import {
  AnalyzeRequestSchema,
  ScoreRequestSchema,
  EVRequestSchema,
  ExplainRequestSchema,
  safeParseRequest
} from './schemas.js';
import {
  ValidationError,
  NoLegalArrangementsError,
  WorkerPoolError,
  isBXSError,
  ensureBXSError
} from './errors.js';

const app = express();

// Middleware setup
app.use(cors());
app.use(express.json());
app.use(requestContextMiddleware);
app.use(markCachedResponse);

// Initialize worker thread pool for async enumeration (BUG-PERF-01 fix)
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const workerPool = new Piscina({
  filename: join(__dirname, 'worker.js'),
  maxThreads: 4, // Adjust based on CPU cores
  minThreads: 2
});

// Log pool initialization
logger.info('worker_pool_initialized', {
  max_threads: 4,
  min_threads: 2
});

// Profile loading
function loadProfile(_profileName: string = 'closed-face'): typeof ClosedFaceBaseline {
  try {
    // TODO: Load profile from packages/engine/src/profiles/${profileName}.json
    // For now, just return baseline - full implementation would merge
    return ClosedFaceBaseline;
  } catch {
    return ClosedFaceBaseline;
  }
}

// Health check endpoint with caching
// Public endpoint for monitoring (no authentication required)
const healthResponse = () => ({
  status: 'healthy',
  timestamp: new Date().toISOString(),
  uptime: process.uptime(),
  version: '1.0.0',
  deployment: process.env.VERCEL_ENV || process.env.NODE_ENV || 'development',
  services: {
    api: true
    // orchestrator: false,  // TODO: Check if orchestrator service exists and is running
    // metrics: false        // TODO: Check if metrics service exists and is running
  }
});

app.get('/health', cacheMiddleware('health'), (req, res) => {
  res.status(200).json(healthResponse());
});

// Additional health endpoint for Vercel/API routing
app.get('/api/bxs/health', cacheMiddleware('health'), (req, res) => {
  res.status(200).json(healthResponse());
});

app.post('/analyze', cacheMiddleware('analyze'), async (req, res, next) => {
  const requestId = (req as any).requestId;

  try {
    // Validate request
    const parseResult = safeParseRequest(
      AnalyzeRequestSchema,
      req.body,
      requestId,
      '/analyze'
    );

    if (!parseResult.success) {
      logger.logValidationError(requestId, '/analyze', {
        issues: parseResult.errors.issues.length
      });
      return res.status(400).json({
        error: 'VALIDATION_ERROR',
        details: parseResult.errors.issues.slice(0, 5) // Limit to first 5 errors
      });
    }

    const { cards, beam } = parseResult.data;

    // Parse cards
    let parsed: Arrangement;
    try {
      parsed = parse13(cards) as unknown as Arrangement;
    } catch (err) {
      logger.warn('card_parsing_failed', { requestId, error: (err as Error).message });
      throw new ValidationError('Failed to parse cards');
    }

    // Log worker submission
    const workerStartTime = Date.now();
    logger.logWorkerActivity('submit', 'enumerate', undefined);

    // BUG-PERF-01 FIX: Execute enumeration in worker thread pool to prevent blocking event loop
    try {
      const result = await workerPool.run({
        cards: parsed,
        beam: beam ?? { backTopK: 80, middleTopK: 80 }
      });

      const workerDuration = Date.now() - workerStartTime;
      logger.logWorkerActivity('complete', 'enumerate', workerDuration);

      res.json(result);
    } catch (workerErr) {
      const workerDuration = Date.now() - workerStartTime;
      logger.logWorkerActivity('error', 'enumerate', workerDuration, (workerErr as Error).message);

      if (workerErr instanceof Error && workerErr.message === 'NO_LEGAL_ARRANGEMENTS') {
        throw new NoLegalArrangementsError();
      }

      throw new WorkerPoolError((workerErr as Error).message);
    }
  } catch (err) {
    if (isBXSError(err)) {
      logger.warn(`error_${err.errorCode.toLowerCase()}`, {
        requestId,
        status_code: err.statusCode,
        message: err.message
      });
      return res.status(err.statusCode).json(err.toJSON());
    }

    const bxsError = ensureBXSError(err);
    logger.error('unhandled_error', err as Error, { requestId });
    return res.status(bxsError.statusCode).json(bxsError.toJSON());
  }
});

app.post('/score', cacheMiddleware('score'), (req, res) => {
  const requestId = (req as any).requestId;

  try {
    // Validate request
    const parseResult = safeParseRequest(
      ScoreRequestSchema,
      req.body,
      requestId,
      '/score'
    );

    if (!parseResult.success) {
      logger.logValidationError(requestId, '/score', {
        issues: parseResult.errors.issues.length
      });
      return res.status(400).json({
        error: 'VALIDATION_ERROR',
        details: parseResult.errors.issues.slice(0, 5)
      });
    }

    const { mine, opp, profile } = parseResult.data;

    // H3 Optimization: Check memoization cache first
    const memo = ScoreMemoization.getInstance();
    const cachedScore = memo.getScore(mine as Arrangement);

    if (cachedScore !== null) {
      logger.logCacheOperation('hit', JSON.stringify(mine), 0);
      // Cache hit: return stored result with minimal processing
      return res.json({ score: cachedScore, cached: true });
    }

    logger.logCacheOperation('miss', JSON.stringify(mine), 0);

    // Cache miss: compute and memoize result
    const rules = loadProfile(profile);
    const result = scoreHeadsUp(mine as Arrangement, opp as Arrangement, rules);

    // Memoize the score for future requests with same arrangement
    const scoreValue = (result as any).score || (result as any).mineScore || 0;
    memo.setScore(mine as Arrangement, scoreValue);

    res.json({ ...result, cached: false });
  } catch (err) {
    if (isBXSError(err)) {
      logger.warn(`error_${err.errorCode.toLowerCase()}`, { requestId });
      return res.status(err.statusCode).json(err.toJSON());
    }

    const bxsError = ensureBXSError(err);
    logger.error('unhandled_error', err as Error, { requestId });
    return res.status(bxsError.statusCode).json(bxsError.toJSON());
  }
});

app.post('/ev', cacheMiddleware('ev'), (req, res) => {
  const requestId = (req as any).requestId;

  try {
    // Validate request
    const parseResult = safeParseRequest(
      EVRequestSchema,
      req.body,
      requestId,
      '/ev'
    );

    if (!parseResult.success) {
      logger.logValidationError(requestId, '/ev', {
        issues: parseResult.errors.issues.length
      });
      return res.status(400).json({
        error: 'VALIDATION_ERROR',
        details: parseResult.errors.issues.slice(0, 5)
      });
    }

    const { mine, samples = 1000, profile } = parseResult.data;

    const evStartTime = Date.now();
    logger.logMetric('ev_estimation_start', samples, 'samples', { requestId });

    const rules = loadProfile(profile);

    // Generate full deck
    const suits: Array<'C'|'D'|'H'|'S'> = ['C', 'D', 'H', 'S'];
    const ranks: number[] = [2,3,4,5,6,7,8,9,10,11,12,13,14];
    const all52: Card[] = [];
    for (const r of ranks) {
      for (const s of suits) {
        all52.push({ r: r as any, s });
      }
    }

    // Get my cards (create a copy to avoid mutation)
    const myCards: Card[] = [...mine.back, ...mine.middle, ...mine.front];

    // Generate random opponent samples
    const oppSamples: Card[][] = [];
    for (let i = 0; i < samples; i++) {
      const deck = [...all52];
      const opp13: Card[] = [];
      // Remove my cards from deck (create a working copy)
      const myCardsCopy = [...myCards];
      const deckMinusMine = deck.filter(c => {
        const idx = myCardsCopy.findIndex(mc => mc.r === c.r && mc.s === c.s);
        if (idx >= 0) {
          myCardsCopy.splice(idx, 1);
          return false;
        }
        return true;
      });
      // Randomly select 13 cards
      for (let j = 0; j < 13; j++) {
        const idx = Math.floor(Math.random() * deckMinusMine.length);
        opp13.push(deckMinusMine.splice(idx, 1)[0]);
      }
      oppSamples.push(opp13);
    }

    const evResult = estimateEV(mine as Arrangement, rules, oppSamples, all52);
    const evDuration = Date.now() - evStartTime;

    logger.logMetric('ev_estimation_complete', evDuration, 'ms', {
      requestId,
      samples: samples.toString()
    });

    res.json(evResult);
  } catch (err) {
    if (isBXSError(err)) {
      logger.warn(`error_${err.errorCode.toLowerCase()}`, { requestId });
      return res.status(err.statusCode).json(err.toJSON());
    }

    const bxsError = ensureBXSError(err);
    logger.error('unhandled_error', err as Error, { requestId });
    return res.status(bxsError.statusCode).json(bxsError.toJSON());
  }
});

// Explanation endpoint (server-side, secure API key)

// Rate limiting for /explain endpoint (stricter than general limiter)
const explainLimiter = rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 20, // Limit each IP to 20 requests per window
  message: 'Too many explanation requests from this IP, please try again later.'
});

// Size limit middleware (64KB max)
const MAX_EXPLAIN_BODY_SIZE = 64 * 1024; // 64KB

app.post(
  '/explain',
  explainLimiter,
  validateContentType('application/json'),
  validateRequestSize(MAX_EXPLAIN_BODY_SIZE),
  async (req, res) => {
  const startTime = Date.now();
  const requestId = (req as any).requestId;

  try {
    // Validate request
    const parseResult = safeParseRequest(
      ExplainRequestSchema,
      req.body,
      requestId,
      '/explain'
    );

    if (!parseResult.success) {
      logger.logValidationError(requestId, '/explain', {
        issues: parseResult.errors.issues.length
      });
      return res.status(400).json({
        error: 'VALIDATION_ERROR',
        details: parseResult.errors.issues.slice(0, 5)
      });
    }

    const { arrangement, ev, candidateCount } = parseResult.data;
    
    // H1 Optimization: Use Gemini singleton (lazy-loaded on first request)
    let geminiService: GeminiService | null = null;
    try {
      geminiService = GeminiService.getInstance();
      logger.logGeminiActivity('init');
    } catch (err) {
      // Fallback: return deterministic explanation without LLM
      logger.logGeminiActivity(
        'error',
        undefined,
        undefined,
        (err as Error).message
      );
      return res.json({
        strategicAssessment: `Arrangement selected from ${candidateCount} candidates. EV: ${ev.mean.toFixed(2)} (±${ev.sd.toFixed(2)}). Scoop probability: ${(ev.pScoop * 100).toFixed(1)}%.`
      });
    }

    const model = geminiService.getModel();

    // Format cards for prompt
    const formatCards = (cards: any[]): string => {
      const rankMap: Record<number, string> = {
        2: '2', 3: '3', 4: '4', 5: '5', 6: '6', 7: '7', 8: '8', 9: '9',
        10: 'T', 11: 'J', 12: 'Q', 13: 'K', 14: 'A'
      };
      return cards.map((c: any) => `${rankMap[c.r]}${c.s}`).join(', ');
    };

    const prompt = `
You are a world-class Binh Xap Xam (Closed-Face Chinese Poker) GTO Analyst (System 2).

Analyze the following arrangement and provide a strategic assessment.

**Arrangement:**
- Front (3 cards): ${formatCards(arrangement.front)}
- Middle (5 cards): ${formatCards(arrangement.middle)}
- Back (5 cards): ${formatCards(arrangement.back)}

**Quantitative Analysis:**
- Expected Value (EV): ${ev.mean.toFixed(2)} points (±${ev.sd.toFixed(2)})
- Scoop Probability: ${(ev.pScoop * 100).toFixed(1)}%
- Candidates Evaluated: ${candidateCount}

**Analysis Guidelines:**
1. Interpret the EV: Positive EV is good, negative is bad. Higher is better.
2. Scoop Equity: Higher scoop probability indicates stronger front/middle hands.
3. Strategic Trade-offs: Explain the balance between royalties and scoop potential.
4. Risk Assessment: Evaluate the risk/reward profile of this arrangement.

Provide a concise (2-3 sentences) strategic assessment explaining why this arrangement is optimal or what trade-offs it represents.
    `;

    const result = await model.generateContent(prompt);
    const response = await result.response;
    const jsonText = response.text();
    
    // Parse structured JSON response
    const parsed = JSON.parse(jsonText);
    
    // Sanitize: ensure no prompt/source leakage
    const sanitized = {
      strategicAssessment: String(parsed.strategicAssessment || '').substring(0, 1000) // Max length
    };

    const latency = Date.now() - startTime;
    const responseSize = JSON.stringify(sanitized).length;

    // Log successful completion
    logger.logGeminiActivity('request', undefined, latency);
    logger.logRequestEnd(
      requestId,
      200,
      latency,
      JSON.stringify(req.body).length,
      responseSize,
      false
    );

    res.json(sanitized);

  } catch (err) {
    const latency = Date.now() - startTime;

    // Handle expected LLM/JSON parsing errors gracefully (no source leakage)
    if (err instanceof SyntaxError || (err instanceof Error && err.message.includes('JSON'))) {
      logger.warn('json_parse_error', {
        requestId,
        error: (err as Error).message,
        latency_ms: latency
      });

      // Try fallback response
      const parseResult = safeParseRequest(
        ExplainRequestSchema,
        req.body,
        requestId,
        '/explain'
      );

      if (parseResult.success) {
        const { ev, candidateCount } = parseResult.data;
        return res.json({
          strategicAssessment: `Arrangement selected from ${candidateCount} candidates. EV: ${ev.mean.toFixed(2)} (±${ev.sd.toFixed(2)}). Scoop probability: ${(ev.pScoop * 100).toFixed(1)}%.`
        });
      } else {
        return res.status(400).json({
          error: 'INVALID_REQUEST',
          message: 'Invalid request format'
        });
      }
    }

    // Handle BXS errors
    if (isBXSError(err)) {
      logger.warn(`error_${err.errorCode.toLowerCase()}`, {
        requestId,
        status_code: err.statusCode,
        latency_ms: latency
      });
      return res.status(err.statusCode).json(err.toJSON());
    }

    // Log unhandled errors
    const bxsError = ensureBXSError(err);
    logger.error('unhandled_error', err as Error, {
      requestId,
      latency_ms: latency,
      endpoint: '/explain'
    });

    return res.status(bxsError.statusCode).json(bxsError.toJSON());
  }
});

// Cache statistics endpoint (admin/monitoring)
app.get('/cache-stats', (req, res) => {
  res.json({
    health: caches.health.getStats(),
    analyze: caches.analyze.getStats(),
    score: caches.score.getStats(),
    ev: caches.ev.getStats(),
    explain: caches.explain.getStats(),
    timestamp: new Date().toISOString()
  });
});

// Prometheus-compatible metrics endpoint (SRE observability)
// Following AWS GameLift + Google SRE best practices
app.get('/metrics', (req, res) => {
  const stats = {
    health: caches.health.getStats(),
    analyze: caches.analyze.getStats(),
    score: caches.score.getStats(),
    ev: caches.ev.getStats(),
    explain: caches.explain.getStats()
  };

  // Calculate aggregated metrics
  const totalRequests = Object.values(stats).reduce((sum, s) => sum + (s.hits + s.misses), 0);
  const totalHits = Object.values(stats).reduce((sum, s) => sum + s.hits, 0);
  const cacheHitRate = totalRequests > 0 ? totalHits / totalRequests : 0;

  // Prometheus text format
  const lines = [
    '# HELP bxs_requests_total Total number of BXS API requests',
    '# TYPE bxs_requests_total counter',
    `bxs_requests_total{endpoint="health"} ${stats.health.hits + stats.health.misses}`,
    `bxs_requests_total{endpoint="analyze"} ${stats.analyze.hits + stats.analyze.misses}`,
    `bxs_requests_total{endpoint="score"} ${stats.score.hits + stats.score.misses}`,
    `bxs_requests_total{endpoint="ev"} ${stats.ev.hits + stats.ev.misses}`,
    `bxs_requests_total{endpoint="explain"} ${stats.explain.hits + stats.explain.misses}`,
    '',
    '# HELP bxs_cache_hit_rate Cache hit rate (0.0 to 1.0)',
    '# TYPE bxs_cache_hit_rate gauge',
    `bxs_cache_hit_rate ${cacheHitRate.toFixed(4)}`,
    '',
    '# HELP bxs_cache_hits_total Total cache hits per endpoint',
    '# TYPE bxs_cache_hits_total counter',
    `bxs_cache_hits_total{endpoint="health"} ${stats.health.hits}`,
    `bxs_cache_hits_total{endpoint="analyze"} ${stats.analyze.hits}`,
    `bxs_cache_hits_total{endpoint="score"} ${stats.score.hits}`,
    `bxs_cache_hits_total{endpoint="ev"} ${stats.ev.hits}`,
    `bxs_cache_hits_total{endpoint="explain"} ${stats.explain.hits}`,
    '',
    '# HELP bxs_cache_misses_total Total cache misses per endpoint',
    '# TYPE bxs_cache_misses_total counter',
    `bxs_cache_misses_total{endpoint="health"} ${stats.health.misses}`,
    `bxs_cache_misses_total{endpoint="analyze"} ${stats.analyze.misses}`,
    `bxs_cache_misses_total{endpoint="score"} ${stats.score.misses}`,
    `bxs_cache_misses_total{endpoint="ev"} ${stats.ev.misses}`,
    `bxs_cache_misses_total{endpoint="explain"} ${stats.explain.misses}`,
    '',
    '# HELP bxs_uptime_seconds Process uptime in seconds',
    '# TYPE bxs_uptime_seconds gauge',
    `bxs_uptime_seconds ${process.uptime().toFixed(2)}`,
    ''
  ];

  res.set('Content-Type', 'text/plain; version=0.0.4; charset=utf-8');
  res.send(lines.join('\n'));
});

// Global error handling middleware (must be last)
app.use(errorHandlerMiddleware);

// Only listen if running directly (not being imported for testing)
if (import.meta.url === `file://${process.argv[1]}`) {
  const port = process.env.PORT || 8080;
  app.listen(port, () => {
    logger.info('server_started', {
      port,
      environment: process.env.NODE_ENV || 'development'
    });
  });
}

export default app; // Export for testing
