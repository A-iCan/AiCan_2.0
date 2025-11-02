// Comprehensive error handling system following SOLID principles

export enum ErrorType {
  VALIDATION = 'VALIDATION',
  AUTHENTICATION = 'AUTHENTICATION',
  AUTHORIZATION = 'AUTHORIZATION',
  PAYMENT = 'PAYMENT',
  FLIGHT_API = 'FLIGHT_API',
  NETWORK = 'NETWORK',
  SYSTEM = 'SYSTEM',
  UNKNOWN = 'UNKNOWN'
}

export enum ErrorSeverity {
  LOW = 'LOW',
  MEDIUM = 'MEDIUM',
  HIGH = 'HIGH',
  CRITICAL = 'CRITICAL'
}

export interface ApplicationError {
  type: ErrorType
  severity: ErrorSeverity
  message: string
  code: string
  timestamp: Date
  context?: Record<string, any>
  stack?: string
  userMessage?: string
}

export interface ErrorLogger {
  logError(error: ApplicationError): Promise<void>
}

export interface ErrorHandler {
  handleError(error: unknown, context?: Record<string, any>): ApplicationError
}

// Single Responsibility: Transform errors into structured format
export class ErrorTransformer implements ErrorHandler {
  handleError(error: unknown, context: Record<string, any> = {}): ApplicationError {
    const baseError: ApplicationError = {
      type: ErrorType.UNKNOWN,
      severity: ErrorSeverity.MEDIUM,
      message: 'An unknown error occurred',
      code: 'UNKNOWN_ERROR',
      timestamp: new Date(),
      context,
      stack: error instanceof Error ? error.stack : undefined
    }

    if (error instanceof Error) {
      baseError.message = error.message
      
      // Pattern matching for error classification
      if (error.message.includes('authentication') || error.message.includes('unauthorized')) {
        baseError.type = ErrorType.AUTHENTICATION
        baseError.severity = ErrorSeverity.HIGH
        baseError.code = 'AUTH_ERROR'
        baseError.userMessage = 'Authentication failed. Please try logging in again.'
      } else if (error.message.includes('payment') || error.message.includes('stripe')) {
        baseError.type = ErrorType.PAYMENT
        baseError.severity = ErrorSeverity.HIGH
        baseError.code = 'PAYMENT_ERROR'
        baseError.userMessage = 'Payment processing failed. Please check your payment details.'
      } else if (error.message.includes('validation')) {
        baseError.type = ErrorType.VALIDATION
        baseError.severity = ErrorSeverity.LOW
        baseError.code = 'VALIDATION_ERROR'
        baseError.userMessage = 'Please check your input and try again.'
      } else if (error.message.includes('network') || error.message.includes('fetch')) {
        baseError.type = ErrorType.NETWORK
        baseError.severity = ErrorSeverity.MEDIUM
        baseError.code = 'NETWORK_ERROR'
        baseError.userMessage = 'Network connection issue. Please try again.'
      }
    }

    return baseError
  }
}

// Single Responsibility: Log errors to console/external service
export class ConsoleErrorLogger implements ErrorLogger {
  async logError(error: ApplicationError): Promise<void> {
    const logEntry = {
      timestamp: error.timestamp.toISOString(),
      type: error.type,
      severity: error.severity,
      code: error.code,
      message: error.message,
      context: error.context,
      stack: error.stack
    }

    console.error('[AiCan Fly Error]', JSON.stringify(logEntry, null, 2))
  }
}

// Single Responsibility: Log errors to external monitoring service
export class MonitoringErrorLogger implements ErrorLogger {
  private endpoint: string

  constructor(endpoint: string) {
    this.endpoint = endpoint
  }

  async logError(error: ApplicationError): Promise<void> {
    try {
      await fetch(this.endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          service: 'aican-fly',
          error: {
            type: error.type,
            severity: error.severity,
            code: error.code,
            message: error.message,
            timestamp: error.timestamp,
            context: error.context,
            stack: error.stack
          }
        })
      })
    } catch (loggingError) {
      console.error('Failed to log error to monitoring service:', loggingError)
    }
  }
}

// Composite pattern: Multiple loggers
export class CompositeErrorLogger implements ErrorLogger {
  private loggers: ErrorLogger[]

  constructor(loggers: ErrorLogger[]) {
    this.loggers = loggers
  }

  async logError(error: ApplicationError): Promise<void> {
    await Promise.allSettled(
      this.loggers.map(logger => logger.logError(error))
    )
  }
}

// Factory pattern for creating error handling system
export class ErrorHandlingFactory {
  static createDevelopmentHandler(): { 
    handler: ErrorHandler
    logger: ErrorLogger 
  } {
    return {
      handler: new ErrorTransformer(),
      logger: new ConsoleErrorLogger()
    }
  }

  static createProductionHandler(): { 
    handler: ErrorHandler
    logger: ErrorLogger 
  } {
    return {
      handler: new ErrorTransformer(),
      logger: new CompositeErrorLogger([
        new ConsoleErrorLogger(),
        new MonitoringErrorLogger('https://monitoring.aican.fly/errors')
      ])
    }
  }
}