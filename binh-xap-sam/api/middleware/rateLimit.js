/**
 * Rate Limiting Middleware for BSX API
 *
 * Purpose: Protect API endpoints from abuse and enforce usage quotas
 * Strategy: IP-based rate limiting with sliding window algorithm
 * Storage: Vercel KV (persistent) - survives serverless cold starts
 *
 * Rate Limits:
 * - Free tier: 10 requests per minute per IP
 * - Burst allowance: 20 requests per minute (short-term)
 *
 * Authority: Standard Operating Procedure v25.0 (KIO-TASK-01)
 */

import { kv } from '@vercel/kv';

const WINDOW_SIZE_MS = 60000; // 1 minute
const MAX_REQUESTS_PER_WINDOW = 10;
const BURST_MAX_REQUESTS = 20;
const KV_KEY_PREFIX = 'rate_limit:';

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
 * Get rate limit key for IP address
 */
function getRateLimitKey(ip) {
  return `${KV_KEY_PREFIX}${ip}`;
}

/**
 * Check if request should be rate limited
 *
 * @param {string} ip - Client IP address
 * @returns {Promise<Object>} - { allowed: boolean, remaining: number, resetAt: number }
 */
async function checkRateLimit(ip) {
  const now = Date.now();
  const windowStart = now - WINDOW_SIZE_MS;
  const key = getRateLimitKey(ip);

  try {
    // Get existing request timestamps from KV
    const storedData = await kv.get(key);
    let requests = [];

    if (storedData && Array.isArray(storedData.requests)) {
      requests = storedData.requests;
    }

    // Filter requests within current window
    requests = requests.filter(timestamp => timestamp > windowStart);

    // Check against limits
    const requestCount = requests.length;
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
  } catch (error) {
    // If KV fails, allow request but log error
    console.error('Rate limit KV error:', error);
    return {
      allowed: true,
      remaining: MAX_REQUESTS_PER_WINDOW,
      resetAt: now + WINDOW_SIZE_MS,
      current: 0,
      limit: MAX_REQUESTS_PER_WINDOW
    };
  }
}

/**
 * Record a request for rate limiting
 */
async function recordRequest(ip) {
  const now = Date.now();
  const key = getRateLimitKey(ip);

  try {
    // Get existing data
    const storedData = await kv.get(key);
    let requests = [];

    if (storedData && Array.isArray(storedData.requests)) {
      requests = storedData.requests;
    }

    // Add current request timestamp
    requests.push(now);

    // Clean up old entries (older than window)
    const windowStart = now - WINDOW_SIZE_MS;
    requests = requests.filter(timestamp => timestamp > windowStart);

    // Store back to KV with TTL (expires after 2 windows to allow cleanup)
    await kv.set(key, {
      requests,
      firstRequest: storedData?.firstRequest || now
    }, { ex: Math.ceil((WINDOW_SIZE_MS * 2) / 1000) }); // TTL in seconds
  } catch (error) {
    // If KV fails, log but don't block request
    console.error('Rate limit record KV error:', error);
  }
}

/**
 * Rate limiting middleware for Vercel serverless functions
 *
 * Usage:
 * import { rateLimitMiddleware } from './middleware/rateLimit.js';
 *
 * export default async function handler(req, res) {
 *   const rateLimitResult = await rateLimitMiddleware(req, res);
 *   if (!rateLimitResult.allowed) {
 *     return; // Response already sent by middleware
 *   }
 *
 *   // Continue with request processing
 * }
 */
export async function rateLimitMiddleware(req, res) {
  // Get client IP
  const clientIP = getClientIP(req);

  // Check rate limit (async with KV)
  const rateLimit = await checkRateLimit(clientIP);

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

  // Record this request (async with KV)
  await recordRequest(clientIP);

  return { allowed: true, rateLimit };
}

/**
 * Get current rate limit statistics (for monitoring)
 */
export async function getRateLimitStats() {
  try {
    // Get all rate limit keys (this is approximate since KV doesn't support wildcard queries)
    // For production, consider using a separate counter or scanning known IPs
    // This is a simplified version that returns basic stats
    
    return {
      storage: 'Vercel KV',
      note: 'Full statistics require KV key scanning (not implemented for performance)',
      totalIPs: 'N/A (KV does not support key enumeration)',
      totalRequests: 'N/A',
      topIPs: []
    };
  } catch (error) {
    console.error('Rate limit stats KV error:', error);
    return {
      storage: 'Vercel KV (error)',
      error: error.message,
      totalIPs: 0,
      totalRequests: 0,
      topIPs: []
    };
  }
}
