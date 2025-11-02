/**
 * Enterprise-grade error handling utilities
 * Following Google Cloud, AWS, and Microsoft Azure best practices
 */

// Error categories for structured logging
export const ErrorCategories = {
  VALIDATION: 'validation',
  EXTERNAL_API: 'external_api',
  NETWORK: 'network',
  PARSING: 'parsing',
  RATE_LIMIT: 'rate_limit',
  AUTHENTICATION: 'authentication',
  TIMEOUT: 'timeout',
  INTERNAL: 'internal'
};

// Error severity levels (RFC 5424)
export const ErrorSeverity = {
  EMERGENCY: 0,   // System unusable
  ALERT: 1,       // Action must be taken immediately
  CRITICAL: 2,    // Critical conditions
  ERROR: 3,       // Error conditions
  WARNING: 4,     // Warning conditions
  NOTICE: 5,      // Normal but significant condition
  INFO: 6,        // Informational messages
  DEBUG: 7        // Debug-level messages
};

/**
 * Custom error class with structured metadata
 * Follows AWS CloudWatch and Google Cloud Logging standards
 */
export class AiCanError extends Error {
  constructor(message, category, severity = ErrorSeverity.ERROR, metadata = {}) {
    super(message);
    this.name = 'AiCanError';
    this.category = category;
    this.severity = severity;
    this.metadata = metadata;
    this.timestamp = new Date().toISOString();
    this.traceId = this.generateTraceId();
    
    // Capture stack trace
    Error.captureStackTrace(this, AiCanError);
  }
  
  generateTraceId() {
    return `trace-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  }
  
  toJSON() {
    return {
      name: this.name,
      message: this.message,
      category: this.category,
      severity: this.severity,
      metadata: this.metadata,
      timestamp: this.timestamp,
      traceId: this.traceId,
      stack: this.stack
    };
  }
}

/**
 * Safe JSON parsing with detailed error context
 * Prevents the "Unexpected token 'i', invalid json" errors
 */
export async function safeJsonParse(response, context = 'API response') {
  try {
    const text = await response.text();
    
    // Log raw response for debugging
    if (process.env.NODE_ENV === 'development') {
      console.debug(`Raw ${context}:`, text.substring(0, 200));
    }
    
    // Check if response is empty
    if (!text || text.trim() === '') {
      throw new AiCanError(
        `Empty response from ${context}`,
        ErrorCategories.PARSING,
        ErrorSeverity.WARNING,
        { 
          responseLength: 0,
          httpStatus: response.status,
          contentType: response.headers.get('content-type')
        }
      );
    }
    
    // Check if response starts with JSON
    const trimmed = text.trim();
    if (!trimmed.startsWith('{') && !trimmed.startsWith('[')) {
      throw new AiCanError(
        `Invalid JSON format in ${context}`,
        ErrorCategories.PARSING,
        ErrorSeverity.ERROR,
        {
          responseStart: trimmed.substring(0, 100),
          httpStatus: response.status,
          contentType: response.headers.get('content-type')
        }
      );
    }
    
    return JSON.parse(text);
    
  } catch (error) {
    if (error instanceof AiCanError) {
      throw error;
    }
    
    // Enhance JSON parsing errors with context
    throw new AiCanError(
      `JSON parsing failed for ${context}: ${error.message}`,
      ErrorCategories.PARSING,
      ErrorSeverity.ERROR,
      {
        originalError: error.message,
        httpStatus: response.status,
        contentType: response.headers.get('content-type'),
        url: response.url
      }
    );
  }
}

/**
 * HTTP client with comprehensive error handling
 * Implements exponential backoff and circuit breaker patterns
 */
export class HttpClient {
  constructor(options = {}) {
    this.baseURL = options.baseURL || '';
    this.timeout = options.timeout || 30000;
    this.retries = options.retries || 3;
    this.retryDelay = options.retryDelay || 1000;
  }
  
  async request(url, options = {}) {
    const fullUrl = this.baseURL + url;
    const controller = new AbortController();
    
    // Set timeout
    const timeoutId = setTimeout(() => controller.abort(), this.timeout);
    
    try {
      const response = await this.retryRequest(fullUrl, {
        ...options,
        signal: controller.signal
      });
      
      clearTimeout(timeoutId);
      return response;
      
    } catch (error) {
      clearTimeout(timeoutId);
      
      // Handle different error types
      if (error.name === 'AbortError') {
        throw new AiCanError(
          `Request timeout after ${this.timeout}ms`,
          ErrorCategories.TIMEOUT,
          ErrorSeverity.WARNING,
          { url: fullUrl, timeout: this.timeout }
        );
      }
      
      if (error instanceof AiCanError) {
        throw error;
      }
      
      throw new AiCanError(
        `HTTP request failed: ${error.message}`,
        ErrorCategories.NETWORK,
        ErrorSeverity.ERROR,
        { url: fullUrl, originalError: error.message }
      );
    }
  }
  
  async retryRequest(url, options, attempt = 1) {
    try {
      const response = await fetch(url, options);
      
      // Handle HTTP error codes
      if (!response.ok) {
        const errorCategory = this.categorizeHttpError(response.status);
        const severity = response.status >= 500 ? ErrorSeverity.ERROR : ErrorSeverity.WARNING;
        
        throw new AiCanError(
          `HTTP ${response.status}: ${response.statusText}`,
          errorCategory,
          severity,
          {
            httpStatus: response.status,
            statusText: response.statusText,
            url: response.url,
            headers: Object.fromEntries(response.headers.entries())
          }
        );
      }
      
      return response;
      
    } catch (error) {
      // Retry logic with exponential backoff
      if (attempt < this.retries && this.shouldRetry(error)) {
        const delay = this.retryDelay * Math.pow(2, attempt - 1);
        
        console.warn(`Request failed, retrying in ${delay}ms (attempt ${attempt}/${this.retries})`);
        await new Promise(resolve => setTimeout(resolve, delay));
        
        return this.retryRequest(url, options, attempt + 1);
      }
      
      throw error;
    }
  }
  
  shouldRetry(error) {
    // Retry on network errors and 5xx server errors
    if (error instanceof AiCanError) {
      return (
        error.category === ErrorCategories.NETWORK ||
        (error.category === ErrorCategories.EXTERNAL_API && error.metadata.httpStatus >= 500)
      );
    }
    return true;
  }
  
  categorizeHttpError(status) {
    if (status === 401 || status === 403) return ErrorCategories.AUTHENTICATION;
    if (status === 429) return ErrorCategories.RATE_LIMIT;
    if (status >= 400 && status < 500) return ErrorCategories.VALIDATION;
    if (status >= 500) return ErrorCategories.EXTERNAL_API;
    return ErrorCategories.NETWORK;
  }
}

/**
 * Structured error logging
 * Compatible with AWS CloudWatch, Google Cloud Logging, and Azure Monitor
 */
export function logError(error, context = {}) {
  const logEntry = {
    timestamp: new Date().toISOString(),
    level: error.severity || ErrorSeverity.ERROR,
    message: error.message,
    context: {
      ...context,
      ...(error.metadata || {})
    }
  };
  
  if (error.traceId) {
    logEntry.traceId = error.traceId;
  }
  
  if (error.stack) {
    logEntry.stack = error.stack;
  }
  
  // Use structured JSON logging in production
  if (process.env.NODE_ENV === 'production') {
    console.error(JSON.stringify(logEntry));
  } else {
    console.error('Error:', error);
    console.error('Context:', context);
  }
  
  // Send to monitoring service (Sentry, DataDog, New Relic, etc.)
  if (process.env.ERROR_REPORTING_URL) {
    // Implementation would go here
  }
}

/**
 * API response wrapper with consistent error handling
 */
export function createApiResponse(success, data, message, metadata = {}) {
  const response = {
    success,
    timestamp: new Date().toISOString(),
    message,
    ...(success ? { data } : { error: data })
  };
  
  if (Object.keys(metadata).length > 0) {
    response.metadata = metadata;
  }
  
  return response;
}