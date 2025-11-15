/**
 * Structured logging utility for BXS API
 * Provides consistent JSON-formatted logs with request tracking and metrics
 * Compliant with observability standards and SOP v25.1
 */

export type LogLevel = 'debug' | 'info' | 'warn' | 'error';

export interface LogContext {
  requestId?: string;
  userId?: string;
  traceId?: string;
  endpoint?: string;
  method?: string;
  [key: string]: any;
}

export interface LogMetrics {
  latency_ms?: number;
  bytes_in?: number;
  bytes_out?: number;
  cache_hit?: boolean;
  cache_size?: number;
  error_count?: number;
  [key: string]: any;
}

class StructuredLogger {
  private static instance: StructuredLogger;
  private context: LogContext = {};
  private isDev = process.env.NODE_ENV === 'development';

  private constructor() {}

  static getInstance(): StructuredLogger {
    if (!StructuredLogger.instance) {
      StructuredLogger.instance = new StructuredLogger();
    }
    return StructuredLogger.instance;
  }

  /**
   * Set global context that applies to all logs from this logger
   */
  setContext(context: Partial<LogContext>): void {
    this.context = { ...this.context, ...context };
  }

  /**
   * Clear global context
   */
  clearContext(): void {
    this.context = {};
  }

  /**
   * Core logging method - outputs structured JSON
   */
  private log(
    level: LogLevel,
    message: string,
    metadata?: LogContext & LogMetrics,
    error?: Error
  ): void {
    const timestamp = new Date().toISOString();

    const logEntry = {
      timestamp,
      level,
      message,
      ...this.context,
      ...metadata,
      ...(error && {
        error_name: error.name,
        error_message: error.message,
        error_stack: this.isDev ? error.stack : undefined
      })
    };

    // Output as JSON for structured logging systems
    console.log(JSON.stringify(logEntry));
  }

  /**
   * Debug level logging
   */
  debug(message: string, metadata?: LogContext & LogMetrics): void {
    this.log('debug', message, metadata);
  }

  /**
   * Info level logging
   */
  info(message: string, metadata?: LogContext & LogMetrics): void {
    this.log('info', message, metadata);
  }

  /**
   * Warning level logging
   */
  warn(message: string, metadata?: LogContext & LogMetrics): void {
    this.log('warn', message, metadata);
  }

  /**
   * Error level logging
   */
  error(message: string, error?: Error, metadata?: LogContext & LogMetrics): void {
    this.log('error', message, metadata, error);
  }

  /**
   * Log API request start
   */
  logRequestStart(
    requestId: string,
    method: string,
    endpoint: string,
    ip?: string
  ): void {
    this.info('api_request_start', {
      requestId,
      method,
      endpoint,
      client_ip: ip
    });
  }

  /**
   * Log API request completion
   */
  logRequestEnd(
    requestId: string,
    statusCode: number,
    latency_ms: number,
    bytes_in: number,
    bytes_out: number,
    cached: boolean = false
  ): void {
    this.info('api_request_end', {
      requestId,
      status_code: statusCode,
      latency_ms,
      bytes_in,
      bytes_out,
      cache_hit: cached
    });
  }

  /**
   * Log validation error
   */
  logValidationError(
    requestId: string,
    endpoint: string,
    details: any
  ): void {
    this.warn('validation_error', {
      requestId,
      endpoint,
      error_details: details
    });
  }

  /**
   * Log cache operation
   */
  logCacheOperation(
    operation: 'hit' | 'miss' | 'set',
    cacheKey: string,
    duration_ms: number
  ): void {
    this.debug('cache_operation', {
      operation,
      cache_key: cacheKey.substring(0, 50), // Truncate for privacy
      duration_ms
    });
  }

  /**
   * Log performance metric
   */
  logMetric(
    metricName: string,
    value: number,
    unit: string,
    tags?: Record<string, string>
  ): void {
    this.info('metric', {
      metric_name: metricName,
      value,
      unit,
      tags
    });
  }

  /**
   * Log worker pool activity
   */
  logWorkerActivity(
    action: 'submit' | 'complete' | 'error',
    taskType: string,
    duration_ms?: number,
    workerError?: string
  ): void {
    this.debug('worker_activity', {
      action,
      task_type: taskType,
      duration_ms,
      ...(workerError && { error: workerError })
    });
  }

  /**
   * Log Gemini service activity
   */
  logGeminiActivity(
    action: 'init' | 'request' | 'cache_hit' | 'error',
    tokens_used?: number,
    latency_ms?: number,
    error?: string
  ): void {
    this.info('gemini_activity', {
      action,
      tokens_used,
      latency_ms,
      ...(error && { error })
    });
  }
}

export const logger = StructuredLogger.getInstance();
