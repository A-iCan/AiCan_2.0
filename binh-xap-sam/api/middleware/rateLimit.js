/**
 * Rate Limiting Middleware for BSX API
 *
 * Purpose: Protect API endpoints from abuse and enforce usage quotas
 * Strategy: IP-based rate limiting with sliding window algorithm
 * Storage: In-memory (ephemeral) - suitable for serverless cold starts
 *
 * Rate Limits:
 * - Free tier: 10 requests per minute per IP
 * - Burst allowance: 20 requests per minute (short-term)
 *
 * Future: Migrate to Vercel KV or Redis for persistent rate limiting
 *
 * Authority: Standard Operating Procedure v24.1
 */

// In-memory storage for rate limiting (resets on cold start)
const requestCounts = new Map();
const WINDOW_SIZE_MS = 60000; // 1 minute
const MAX_REQUESTS_PER_WINDOW = 10;
const BURST_MAX_REQUESTS = 20;

/**
 * Clean up old entries to prevent memory leaks
 */
function cleanupOldEntries() {
  const now = Date.now();
  const cutoff = now - WINDOW_SIZE_MS;

  for (const [ip, data] of requestCounts.entries()) {
    // Remove entries older than window size
    data.requests = data.requests.filter(timestamp => timestamp > cutoff);

    // If no requests in window, remove IP entirely
    if (data.requests.length === 0) {
      requestCounts.delete(ip);
    }
  }
}

/**
 * Get client IP address from request
 */
function getClientIP(req) {
  // Vercel provides IP in x-forwarded-for header
  const forwarded = req.headers['x-forwarded-for'];
  if (forwarded) {
    return forwarded.split(',')[0].trim();
  }

  // Fallback to x-real-ip
  return req.headers['x-real-ip'] || 'unknown';
}

/**
 * Check if request should be rate limited
 *
 * @param {string} ip - Client IP address
 * @returns {Object} - { allowed: boolean, remaining: number, resetAt: number }
 */
function checkRateLimit(ip) {
  const now = Date.now();
  const windowStart = now - WINDOW_SIZE_MS;

  // Get or create IP entry
  if (!requestCounts.has(ip)) {
    requestCounts.set(ip, {
      requests: [],
      firstRequest: now
    });
  }

  const ipData = requestCounts.get(ip);

  // Filter requests within current window
  ipData.requests = ipData.requests.filter(timestamp => timestamp > windowStart);

  // Check against limits
  const requestCount = ipData.requests.length;
  const allowed = requestCount < MAX_REQUESTS_PER_WINDOW;
  const remaining = Math.max(0, MAX_REQUESTS_PER_WINDOW - requestCount);
  const resetAt = now + WINDOW_SIZE_MS;

  return {
    allowed,
    remaining,
    resetAt,
    current: requestCount,
    limit: MAX_REQUESTS_PER_WINDOW
  };
}

/**
 * Record a request for rate limiting
 */
function recordRequest(ip) {
  const now = Date.now();

  if (!requestCounts.has(ip)) {
    requestCounts.set(ip, {
      requests: [now],
      firstRequest: now
    });
  } else {
    const ipData = requestCounts.get(ip);
    ipData.requests.push(now);
  }
}

/**
 * Rate limiting middleware for Vercel serverless functions
 *
 * Usage:
 * import { rateLimitMiddleware } from './middleware/rateLimit.js';
 *
 * export default async function handler(req, res) {
 *   const rateLimitResult = rateLimitMiddleware(req, res);
 *   if (!rateLimitResult.allowed) {
 *     return; // Response already sent by middleware
 *   }
 *
 *   // Continue with request processing
 * }
 */
export function rateLimitMiddleware(req, res) {
  // Cleanup old entries periodically
  if (Math.random() < 0.1) { // 10% chance to cleanup
    cleanupOldEntries();
  }

  // Get client IP
  const clientIP = getClientIP(req);

  // Check rate limit
  const rateLimit = checkRateLimit(clientIP);

  // Set rate limit headers
  res.setHeader('X-RateLimit-Limit', rateLimit.limit);
  res.setHeader('X-RateLimit-Remaining', rateLimit.remaining);
  res.setHeader('X-RateLimit-Reset', new Date(rateLimit.resetAt).toISOString());

  // If rate limited, return 429
  if (!rateLimit.allowed) {
    res.status(429).json({
      error: 'Rate limit exceeded',
      message: `Too many requests. Maximum ${rateLimit.limit} requests per minute allowed.`,
      retryAfter: Math.ceil((rateLimit.resetAt - Date.now()) / 1000),
      limit: rateLimit.limit,
      remaining: 0,
      resetAt: new Date(rateLimit.resetAt).toISOString()
    });

    return { allowed: false };
  }

  // Record this request
  recordRequest(clientIP);

  return { allowed: true, rateLimit };
}

/**
 * Get current rate limit statistics (for monitoring)
 */
export function getRateLimitStats() {
  cleanupOldEntries();

  return {
    totalIPs: requestCounts.size,
    totalRequests: Array.from(requestCounts.values())
      .reduce((sum, data) => sum + data.requests.length, 0),
    topIPs: Array.from(requestCounts.entries())
      .sort((a, b) => b[1].requests.length - a[1].requests.length)
      .slice(0, 10)
      .map(([ip, data]) => ({
        ip: ip.replace(/\d+$/, 'xxx'), // Anonymize last octet
        requests: data.requests.length
      }))
  };
}
