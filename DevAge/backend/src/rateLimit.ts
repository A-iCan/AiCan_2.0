import rateLimit from 'express-rate-limit';

// 30 requests per minute for analysis
export const analyzeLimiter = rateLimit({
  windowMs: 60 * 1000, // 1 minute
  max: 30,
  standardHeaders: true,
  legacyHeaders: false,
  message: { error: "Too many analysis requests. Please try again in 1 minute." }
});

// 120 requests per minute for telemetry
export const telemetryLimiter = rateLimit({
  windowMs: 60 * 1000, // 1 minute
  max: 120,
  standardHeaders: true,
  legacyHeaders: false,
  message: { error: "Telemetry rate limit exceeded." }
});
