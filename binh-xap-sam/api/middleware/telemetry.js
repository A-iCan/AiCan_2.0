/**
 * Usage Telemetry Middleware for BSX API
 *
 * Purpose: Track API usage metrics for monitoring and billing
 * Metrics: Request count, response times, error rates, endpoints hit
 *
 * Storage: In-memory aggregation with periodic logging
 * Future: Send to analytics service (Vercel Analytics, PostHog, etc.)
 *
 * Authority: Standard Operating Procedure v24.1
 */

// In-memory telemetry storage
const telemetryData = {
  requests: {
    total: 0,
    byEndpoint: {},
    byStatus: {},
    byIP: {}
  },
  performance: {
    responseTimes: [],
    totalResponseTime: 0,
    count: 0
  },
  errors: {
    total: 0,
    byType: {}
  },
  startTime: Date.now()
};

/**
 * Record API request start
 */
export function startRequestTracking(req) {
  const startTime = Date.now();
  const endpoint = req.url || 'unknown';
  const method = req.method || 'GET';
  const ip = getClientIP(req);

  return {
    startTime,
    endpoint,
    method,
    ip
  };
}

/**
 * Record API request completion
 */
export function endRequestTracking(trackingData, res, statusCode) {
  const endTime = Date.now();
  const responseTime = endTime - trackingData.startTime;

  // Update total requests
  telemetryData.requests.total++;

  // Update by endpoint
  const endpointKey = `${trackingData.method} ${trackingData.endpoint}`;
  telemetryData.requests.byEndpoint[endpointKey] =
    (telemetryData.requests.byEndpoint[endpointKey] || 0) + 1;

  // Update by status code
  telemetryData.requests.byStatus[statusCode] =
    (telemetryData.requests.byStatus[statusCode] || 0) + 1;

  // Update by IP (anonymized)
  const anonymizedIP = anonymizeIP(trackingData.ip);
  telemetryData.requests.byIP[anonymizedIP] =
    (telemetryData.requests.byIP[anonymizedIP] || 0) + 1;

  // Update performance metrics
  telemetryData.performance.responseTimes.push(responseTime);
  telemetryData.performance.totalResponseTime += responseTime;
  telemetryData.performance.count++;

  // Keep only last 1000 response times to prevent memory issues
  if (telemetryData.performance.responseTimes.length > 1000) {
    telemetryData.performance.responseTimes =
      telemetryData.performance.responseTimes.slice(-1000);
  }

  // Track errors
  if (statusCode >= 400) {
    telemetryData.errors.total++;
    const errorType = statusCode >= 500 ? 'server_error' : 'client_error';
    telemetryData.errors.byType[errorType] =
      (telemetryData.errors.byType[errorType] || 0) + 1;
  }

  // Log request (console output appears in Vercel logs)
  console.log(JSON.stringify({
    type: 'api_request',
    timestamp: new Date(endTime).toISOString(),
    method: trackingData.method,
    endpoint: trackingData.endpoint,
    statusCode,
    responseTimeMs: responseTime,
    ip: anonymizedIP
  }));

  return {
    responseTime,
    statusCode
  };
}

/**
 * Get client IP address
 */
function getClientIP(req) {
  const forwarded = req.headers['x-forwarded-for'];
  if (forwarded) {
    return forwarded.split(',')[0].trim();
  }
  return req.headers['x-real-ip'] || 'unknown';
}

/**
 * Anonymize IP address (remove last octet for IPv4)
 */
function anonymizeIP(ip) {
  if (ip === 'unknown') return 'unknown';

  // IPv4: Replace last octet with xxx
  if (ip.includes('.')) {
    const parts = ip.split('.');
    if (parts.length === 4) {
      parts[3] = 'xxx';
      return parts.join('.');
    }
  }

  // IPv6: Replace last segment with xxxx
  if (ip.includes(':')) {
    const parts = ip.split(':');
    parts[parts.length - 1] = 'xxxx';
    return parts.join(':');
  }

  return ip;
}

/**
 * Calculate percentile from array of values
 */
function calculatePercentile(values, percentile) {
  if (values.length === 0) return 0;

  const sorted = [...values].sort((a, b) => a - b);
  const index = Math.ceil((percentile / 100) * sorted.length) - 1;
  return sorted[Math.max(0, index)];
}

/**
 * Get current telemetry summary
 */
export function getTelemetrySummary() {
  const uptime = Date.now() - telemetryData.startTime;
  const responseTimes = telemetryData.performance.responseTimes;

  return {
    uptime: {
      milliseconds: uptime,
      seconds: Math.floor(uptime / 1000),
      formatted: formatUptime(uptime)
    },
    requests: {
      total: telemetryData.requests.total,
      byEndpoint: telemetryData.requests.byEndpoint,
      byStatus: telemetryData.requests.byStatus,
      topIPs: getTopIPs(5)
    },
    performance: {
      avgResponseTimeMs: telemetryData.performance.count > 0
        ? Math.round(telemetryData.performance.totalResponseTime / telemetryData.performance.count)
        : 0,
      p50ResponseTimeMs: calculatePercentile(responseTimes, 50),
      p95ResponseTimeMs: calculatePercentile(responseTimes, 95),
      p99ResponseTimeMs: calculatePercentile(responseTimes, 99),
      minResponseTimeMs: responseTimes.length > 0 ? Math.min(...responseTimes) : 0,
      maxResponseTimeMs: responseTimes.length > 0 ? Math.max(...responseTimes) : 0
    },
    errors: {
      total: telemetryData.errors.total,
      rate: telemetryData.requests.total > 0
        ? (telemetryData.errors.total / telemetryData.requests.total * 100).toFixed(2) + '%'
        : '0%',
      byType: telemetryData.errors.byType
    },
    timestamp: new Date().toISOString()
  };
}

/**
 * Get top N IPs by request count
 */
function getTopIPs(limit) {
  return Object.entries(telemetryData.requests.byIP)
    .sort((a, b) => b[1] - a[1])
    .slice(0, limit)
    .map(([ip, count]) => ({ ip, count }));
}

/**
 * Format uptime duration
 */
function formatUptime(milliseconds) {
  const seconds = Math.floor(milliseconds / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);

  if (days > 0) return `${days}d ${hours % 24}h ${minutes % 60}m`;
  if (hours > 0) return `${hours}h ${minutes % 60}m ${seconds % 60}s`;
  if (minutes > 0) return `${minutes}m ${seconds % 60}s`;
  return `${seconds}s`;
}

/**
 * Telemetry middleware wrapper for Vercel serverless functions
 *
 * Usage:
 * import { telemetryMiddleware } from './middleware/telemetry.js';
 *
 * export default async function handler(req, res) {
 *   return telemetryMiddleware(req, res, async () => {
 *     // Your handler logic here
 *     return res.status(200).json({ success: true });
 *   });
 * }
 */
export async function telemetryMiddleware(req, res, handlerFn) {
  const tracking = startRequestTracking(req);

  // Store original res.status and res.json methods
  const originalStatus = res.status.bind(res);
  const originalJson = res.json.bind(res);
  let statusCode = 200;

  // Override res.status to capture status code
  res.status = function(code) {
    statusCode = code;
    return originalStatus(code);
  };

  // Override res.json to capture when response is sent
  res.json = function(data) {
    endRequestTracking(tracking, res, statusCode);
    return originalJson(data);
  };

  try {
    // Execute the actual handler
    const result = await handlerFn();

    // If handler didn't send response, track it now
    if (!res.headersSent) {
      endRequestTracking(tracking, res, statusCode);
    }

    return result;
  } catch (error) {
    // Track error
    endRequestTracking(tracking, res, 500);

    // Re-throw to let handler deal with it
    throw error;
  }
}

/**
 * Reset telemetry data (for testing)
 */
export function resetTelemetry() {
  telemetryData.requests = {
    total: 0,
    byEndpoint: {},
    byStatus: {},
    byIP: {}
  };
  telemetryData.performance = {
    responseTimes: [],
    totalResponseTime: 0,
    count: 0
  };
  telemetryData.errors = {
    total: 0,
    byType: {}
  };
  telemetryData.startTime = Date.now();
}
