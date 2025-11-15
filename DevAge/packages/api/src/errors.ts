/**
 * Custom error types for BXS API
 * Provides structured error handling with HTTP status codes and detailed messages
 * Compliant with SOP v25.1 error handling standards
 */

/**
 * Base error class for BXS API
 */
export class BXSError extends Error {
  statusCode: number;
  errorCode: string;
  details?: Record<string, any>;

  constructor(
    statusCode: number,
    errorCode: string,
    message: string,
    details?: Record<string, any>
  ) {
    super(message);
    this.statusCode = statusCode;
    this.errorCode = errorCode;
    this.details = details;
    Object.setPrototypeOf(this, BXSError.prototype);
  }

  toJSON() {
    return {
      error: this.errorCode,
      message: this.message,
      statusCode: this.statusCode,
      ...(this.details && { details: this.details })
    };
  }
}

/**
 * Validation error (400)
 * Thrown when request validation fails
 */
export class ValidationError extends BXSError {
  constructor(
    message: string,
    details?: Record<string, any>
  ) {
    super(400, 'VALIDATION_ERROR', message, details);
    Object.setPrototypeOf(this, ValidationError.prototype);
  }
}

/**
 * Game logic error (400)
 * Thrown when no legal arrangements exist for a hand
 */
export class NoLegalArrangementsError extends BXSError {
  constructor(details?: Record<string, any>) {
    super(
      400,
      'NO_LEGAL_ARRANGEMENTS',
      'No legal arrangements found for this hand',
      details
    );
    Object.setPrototypeOf(this, NoLegalArrangementsError.prototype);
  }
}

/**
 * Rate limit error (429)
 * Thrown when rate limit is exceeded
 */
export class RateLimitError extends BXSError {
  constructor(message: string = 'Too many requests') {
    super(429, 'RATE_LIMIT_EXCEEDED', message);
    Object.setPrototypeOf(this, RateLimitError.prototype);
  }
}

/**
 * Invalid content type error (415)
 * Thrown when Content-Type header is incorrect
 */
export class InvalidContentTypeError extends BXSError {
  constructor(expected: string, received?: string) {
    super(
      415,
      'INVALID_CONTENT_TYPE',
      `Content-Type must be ${expected}`,
      { expected, received }
    );
    Object.setPrototypeOf(this, InvalidContentTypeError.prototype);
  }
}

/**
 * Payload too large error (413)
 * Thrown when request body exceeds size limit
 */
export class PayloadTooLargeError extends BXSError {
  constructor(maxBytes: number, receivedBytes?: number) {
    super(
      413,
      'PAYLOAD_TOO_LARGE',
      `Request body exceeds ${maxBytes} bytes`,
      { max_bytes: maxBytes, received_bytes: receivedBytes }
    );
    Object.setPrototypeOf(this, PayloadTooLargeError.prototype);
  }
}

/**
 * Internal server error (500)
 * Thrown for unexpected/unhandled errors
 */
export class InternalError extends BXSError {
  originalError?: Error;

  constructor(message: string = 'Internal server error', originalError?: Error) {
    super(500, 'INTERNAL_ERROR', message);
    this.originalError = originalError;
    Object.setPrototypeOf(this, InternalError.prototype);
  }
}

/**
 * Worker pool error (503)
 * Thrown when worker pool is unavailable
 */
export class WorkerPoolError extends BXSError {
  constructor(message: string = 'Worker pool is unavailable') {
    super(503, 'WORKER_POOL_ERROR', message);
    Object.setPrototypeOf(this, WorkerPoolError.prototype);
  }
}

/**
 * LLM service error (503)
 * Thrown when Gemini API is unavailable
 */
export class LLMServiceError extends BXSError {
  constructor(message: string = 'LLM service is unavailable') {
    super(503, 'LLM_SERVICE_ERROR', message);
    Object.setPrototypeOf(this, LLMServiceError.prototype);
  }
}

/**
 * Type guard to check if error is a BXSError
 */
export function isBXSError(error: any): error is BXSError {
  return error instanceof BXSError;
}

/**
 * Type guard to check if error is a specific BXSError subclass
 */
export function isBXSErrorOf<T extends BXSError>(
  error: any,
  errorClass: new (...args: any[]) => T
): error is T {
  return error instanceof errorClass;
}

/**
 * Convert any error to BXSError for consistent handling
 */
export function ensureBXSError(error: any): BXSError {
  if (isBXSError(error)) {
    return error;
  }

  if (error instanceof Error) {
    // Try to infer error type from message or name
    if (error.message.includes('NO_LEGAL_ARRANGEMENTS')) {
      return new NoLegalArrangementsError();
    }
    return new InternalError(error.message, error);
  }

  return new InternalError(String(error));
}
