/**
 * Enterprise-grade monitoring and observability system for AiCan Fly
 * Implements comprehensive logging, metrics, and error tracking
 */

interface LogEntry {
  level: 'info' | 'warn' | 'error' | 'debug';
  message: string;
  timestamp: string;
  service: string;
  version?: string;
  metadata?: Record<string, any>;
  userId?: string;
  sessionId?: string;
  requestId?: string;
}

interface MetricEntry {
  name: string;
  value: number;
  unit: 'count' | 'ms' | 'bytes' | 'percent';
  timestamp: string;
  tags?: Record<string, string>;
}

interface SecurityEvent {
  type: 'authentication_failure' | 'rate_limit_exceeded' | 'suspicious_activity' | 'payment_fraud_attempt';
  severity: 'low' | 'medium' | 'high' | 'critical';
  ip: string;
  userAgent: string;
  timestamp: string;
  details: Record<string, any>;
}

class MonitoringSystem {
  private serviceName: string;
  private version: string;
  private environment: string;
  private logs: LogEntry[] = [];
  private metrics: MetricEntry[] = [];
  private securityEvents: SecurityEvent[] = [];
  
  constructor() {
    this.serviceName = 'aican-fly';
    this.version = process.env.APP_VERSION || '1.0.0';
    this.environment = process.env.NODE_ENV || 'development';
  }

  // Logging system
  log(level: LogEntry['level'], message: string, metadata?: Record<string, any>) {
    const entry: LogEntry = {
      level,
      message,
      timestamp: new Date().toISOString(),
      service: this.serviceName,
      version: this.version,
      metadata
    };

    this.logs.push(entry);
    
    // Console output with structured format
    const logLine = `[${entry.timestamp}] ${level.toUpperCase()} ${this.serviceName}: ${message}`;
    
    switch (level) {
      case 'error':
        console.error(logLine, metadata);
        break;
      case 'warn':
        console.warn(logLine, metadata);
        break;
      case 'debug':
        console.debug(logLine, metadata);
        break;
      default:
        console.log(logLine, metadata);
    }

    // Keep only last 1000 logs in memory
    if (this.logs.length > 1000) {
      this.logs = this.logs.slice(-1000);
    }
  }

  info(message: string, metadata?: Record<string, any>) {
    this.log('info', message, metadata);
  }

  warn(message: string, metadata?: Record<string, any>) {
    this.log('warn', message, metadata);
  }

  error(message: string, error?: Error, metadata?: Record<string, any>) {
    const errorMetadata = {
      ...metadata,
      error: error ? {
        name: error.name,
        message: error.message,
        stack: error.stack
      } : undefined
    };
    this.log('error', message, errorMetadata);
  }

  debug(message: string, metadata?: Record<string, any>) {
    if (this.environment === 'development') {
      this.log('debug', message, metadata);
    }
  }

  // Metrics system
  recordMetric(name: string, value: number, unit: MetricEntry['unit'], tags?: Record<string, string>) {
    const metric: MetricEntry = {
      name,
      value,
      unit,
      timestamp: new Date().toISOString(),
      tags
    };

    this.metrics.push(metric);
    
    // Log metric
    this.debug(`Metric recorded: ${name}=${value}${unit}`, { tags });

    // Keep only last 10000 metrics in memory
    if (this.metrics.length > 10000) {
      this.metrics = this.metrics.slice(-10000);
    }
  }

  // Performance monitoring
  recordResponseTime(endpoint: string, duration: number, statusCode: number) {
    this.recordMetric('http_request_duration', duration, 'ms', {
      endpoint,
      status_code: statusCode.toString()
    });
  }

  recordPaymentAttempt(success: boolean, amount?: number, error?: string) {
    this.recordMetric('payment_attempts', 1, 'count', {
      success: success.toString(),
      error: error || 'none'
    });

    if (success && amount) {
      this.recordMetric('payment_amount', amount, 'count', { currency: 'usd' });
    }
  }

  recordAIRequest(provider: string, duration: number, tokensUsed?: number) {
    this.recordMetric('ai_request_duration', duration, 'ms', { provider });
    
    if (tokensUsed) {
      this.recordMetric('ai_tokens_used', tokensUsed, 'count', { provider });
    }
  }

  // Security monitoring
  recordSecurityEvent(event: Omit<SecurityEvent, 'timestamp'>) {
    const securityEvent: SecurityEvent = {
      ...event,
      timestamp: new Date().toISOString()
    };

    this.securityEvents.push(securityEvent);
    
    // Log security event
    this.warn(`Security event: ${event.type}`, {
      severity: event.severity,
      ip: event.ip,
      details: event.details
    });

    // Keep only last 1000 security events in memory
    if (this.securityEvents.length > 1000) {
      this.securityEvents = this.securityEvents.slice(-1000);
    }

    // Alert on critical events
    if (event.severity === 'critical') {
      this.error(`CRITICAL SECURITY EVENT: ${event.type}`, undefined, {
        event: securityEvent
      });
    }
  }

  // Health check system
  getHealthStatus() {
    const now = Date.now();
    const oneHour = 60 * 60 * 1000;
    
    // Count recent errors
    const recentErrors = this.logs.filter(log => 
      log.level === 'error' && 
      (now - new Date(log.timestamp).getTime()) < oneHour
    ).length;

    // Count recent security events
    const recentSecurityEvents = this.securityEvents.filter(event => 
      (now - new Date(event.timestamp).getTime()) < oneHour
    ).length;

    // Determine health status
    let status: 'healthy' | 'degraded' | 'unhealthy' = 'healthy';
    
    if (recentErrors > 10 || recentSecurityEvents > 5) {
      status = 'degraded';
    }
    
    if (recentErrors > 50 || recentSecurityEvents > 20) {
      status = 'unhealthy';
    }

    return {
      status,
      timestamp: new Date().toISOString(),
      service: this.serviceName,
      version: this.version,
      environment: this.environment,
      uptime: process.uptime(),
      memory_usage: process.memoryUsage(),
      recent_errors: recentErrors,
      recent_security_events: recentSecurityEvents,
      total_logs: this.logs.length,
      total_metrics: this.metrics.length
    };
  }

  // Export data for external monitoring services
  exportLogs(since?: string) {
    const sinceDate = since ? new Date(since) : new Date(Date.now() - 24 * 60 * 60 * 1000);
    
    return this.logs.filter(log => 
      new Date(log.timestamp) >= sinceDate
    );
  }

  exportMetrics(since?: string) {
    const sinceDate = since ? new Date(since) : new Date(Date.now() - 24 * 60 * 60 * 1000);
    
    return this.metrics.filter(metric => 
      new Date(metric.timestamp) >= sinceDate
    );
  }

  exportSecurityEvents(since?: string) {
    const sinceDate = since ? new Date(since) : new Date(Date.now() - 24 * 60 * 60 * 1000);
    
    return this.securityEvents.filter(event => 
      new Date(event.timestamp) >= sinceDate
    );
  }

  // Clear old data
  cleanup() {
    const oneWeek = 7 * 24 * 60 * 60 * 1000;
    const cutoff = new Date(Date.now() - oneWeek);

    this.logs = this.logs.filter(log => new Date(log.timestamp) > cutoff);
    this.metrics = this.metrics.filter(metric => new Date(metric.timestamp) > cutoff);
    this.securityEvents = this.securityEvents.filter(event => new Date(event.timestamp) > cutoff);

    this.info('Monitoring data cleanup completed', {
      logs_remaining: this.logs.length,
      metrics_remaining: this.metrics.length,
      security_events_remaining: this.securityEvents.length
    });
  }
}

// Singleton instance
export const monitoring = new MonitoringSystem();

// Request monitoring middleware helper
export function withMonitoring<T extends (...args: any[]) => any>(
  name: string,
  handler: T
): T {
  return (async (...args: any[]) => {
    const startTime = Date.now();
    const requestId = Math.random().toString(36).substring(7);
    
    monitoring.info(`${name} started`, { requestId });
    
    try {
      const result = await handler(...args);
      const duration = Date.now() - startTime;
      
      monitoring.recordResponseTime(name, duration, 200);
      monitoring.info(`${name} completed successfully`, { 
        requestId, 
        duration: `${duration}ms` 
      });
      
      return result;
    } catch (error) {
      const duration = Date.now() - startTime;
      
      monitoring.recordResponseTime(name, duration, 500);
      monitoring.error(`${name} failed`, error as Error, { 
        requestId, 
        duration: `${duration}ms` 
      });
      
      throw error;
    }
  }) as T;
}

export default monitoring;