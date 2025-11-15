/**
 * Express middleware for BXS API
 * Provides request context tracking, logging, and error handling
 */

import express from 'express';
import { logger } from './logger.js';

/**
 * Generate a unique request ID for tracking
 */
export function generateRequestId(): string {
  return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
}

/**
 * Middleware to inject request context (ID, timestamp, client IP)
 */
export function requestContextMiddleware(
  req: express.Request,
  res: express.Response,
  _next: express.NextFunction
): void {
  const requestId = generateRequestId();
  const method = req.method;
  const endpoint = req.path;
  const clientIp = req.ip || 'unknown';

  // Attach to request object for downstream use
  (req as any).requestId = requestId;
  (req as any).startTime = Date.now();

  // Log request start
  logger.logRequestStart(requestId, method, endpoint, clientIp);

  // Intercept response to log completion
  const originalSend = res.send.bind(res);
  res.send = function(data: any) {
    const latency = Date.now() - (req as any).startTime;
    const statusCode = res.statusCode;
    const bytesIn = req.get('content-length')
      ? parseInt(req.get('content-length') || '0', 10)
      : 0;
    const bytesOut = typeof data === 'string' ? data.length : JSON.stringify(data).length;
    const cached = (res as any).cached || false;

    logger.logRequestEnd(requestId, statusCode, latency, bytesIn, bytesOut, cached);

    return originalSend(data);
  };

  _next();
}

/**
 * Express error handling middleware (must be last)
 */
export function errorHandlerMiddleware(
  err: any,
  req: express.Request,
  res: express.Response,
  _next: express.NextFunction
): void {
  const requestId = (req as any).requestId || 'unknown';
  const message = err instanceof Error ? err.message : String(err);
  const statusCode = err.statusCode || 500;

  logger.error(
    'unhandled_error',
    err instanceof Error ? err : new Error(message),
    {
      requestId,
      status_code: statusCode,
      endpoint: req.path,
      method: req.method
    }
  );

  // Send error response (no source code leakage)
  res.status(statusCode).json({
    error: 'INTERNAL_ERROR',
    message: statusCode === 500 ? 'Internal server error' : message,
    requestId
  });
}

/**
 * Middleware to mark cached responses
 */
export function markCachedResponse(
  _req: express.Request,
  res: express.Response,
  next: express.NextFunction
): void {
  const originalJson = res.json.bind(res);
  res.json = function(data: any) {
    if (data.cached === true) {
      (res as any).cached = true;
    }
    return originalJson(data);
  };
  next();
}

/**
 * Middleware to validate request size
 */
export function validateRequestSize(maxBytes: number = 64 * 1024) {
  return (
    req: express.Request,
    res: express.Response,
    next: express.NextFunction
  ): void => {
    const contentLength = parseInt(req.get('content-length') || '0', 10);

    if (contentLength > maxBytes) {
      const requestId = (req as any).requestId || 'unknown';
      logger.logValidationError(requestId, req.path, {
        error: 'PAYLOAD_TOO_LARGE',
        max_bytes: maxBytes,
        received_bytes: contentLength
      });

      res.status(413).json({
        error: 'PAYLOAD_TOO_LARGE',
        message: `Request body exceeds ${maxBytes} bytes`
      });
      return;
    }

    next();
  };
}

/**
 * Middleware to validate content type
 */
export function validateContentType(expectedType: string) {
  return (
    _req: express.Request,
    res: express.Response,
    next: express.NextFunction
  ): void => {
    const contentType = _req.get('content-type')?.toLowerCase();

    if (contentType !== expectedType.toLowerCase()) {
      const requestId = (_req as any).requestId || 'unknown';
      logger.logValidationError(requestId, _req.path, {
        error: 'INVALID_CONTENT_TYPE',
        expected: expectedType,
        received: contentType || 'not specified'
      });

      res.status(415).json({
        error: 'INVALID_CONTENT_TYPE',
        message: `Content-Type must be ${expectedType}`
      });
      return;
    }

    next();
  };
}
