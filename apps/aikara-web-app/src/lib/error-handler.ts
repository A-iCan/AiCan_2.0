// Comprehensive error handling for YouTube download microservice

export enum ErrorType {
  INVALID_URL = 'INVALID_URL',
  NETWORK_ERROR = 'NETWORK_ERROR',
  TIMEOUT = 'TIMEOUT',
  RATE_LIMIT = 'RATE_LIMIT',
  CONTENT_UNAVAILABLE = 'CONTENT_UNAVAILABLE',
  COPYRIGHT_RESTRICTED = 'COPYRIGHT_RESTRICTED',
  PRIVATE_VIDEO = 'PRIVATE_VIDEO',
  DELETED_VIDEO = 'DELETED_VIDEO',
  REGION_BLOCKED = 'REGION_BLOCKED',
  AGE_RESTRICTED = 'AGE_RESTRICTED',
  LIVE_STREAM = 'LIVE_STREAM',
  PREMIUM_CONTENT = 'PREMIUM_CONTENT',
  FILE_TOO_LARGE = 'FILE_TOO_LARGE',
  MEMORY_LIMIT = 'MEMORY_LIMIT',
  PROCESSING_ERROR = 'PROCESSING_ERROR',
  STREAM_ERROR = 'STREAM_ERROR',
  CACHE_ERROR = 'CACHE_ERROR',
  EXTRACTION_FAILED = 'EXTRACTION_FAILED',
  UNSUPPORTED_FORMAT = 'UNSUPPORTED_FORMAT',
  SERVER_ERROR = 'SERVER_ERROR',
  UNKNOWN_ERROR = 'UNKNOWN_ERROR'
}

export interface ErrorDetails {
  type: ErrorType
  message: string
  code: string
  statusCode: number
  retryable: boolean
  fallbackAvailable: boolean
  userMessage: string
  technicalDetails?: string
  suggestedAction?: string
  timestamp: number
}

export interface FallbackStrategy {
  name: string
  priority: number
  execute: () => Promise<any>
  condition: (error: ErrorDetails) => boolean
}

export class YouTubeDownloadError extends Error {
  public readonly details: ErrorDetails

  constructor(details: Partial<ErrorDetails> & { type: ErrorType; message: string }) {
    super(details.message)
    this.name = 'YouTubeDownloadError'
    
    this.details = {
      type: details.type,
      message: details.message,
      code: details.code || details.type,
      statusCode: details.statusCode || 500,
      retryable: details.retryable ?? false,
      fallbackAvailable: details.fallbackAvailable ?? false,
      userMessage: details.userMessage || this.generateUserMessage(details.type),
      technicalDetails: details.technicalDetails,
      suggestedAction: details.suggestedAction || this.generateSuggestedAction(details.type),
      timestamp: Date.now()
    }
  }

  private generateUserMessage(type: ErrorType): string {
    const messages = {
      [ErrorType.INVALID_URL]: 'The provided URL is not a valid YouTube link',
      [ErrorType.NETWORK_ERROR]: 'Unable to connect to YouTube. Please check your internet connection',
      [ErrorType.TIMEOUT]: 'The download took too long and was cancelled',
      [ErrorType.RATE_LIMIT]: 'Too many requests. Please wait a moment before trying again',
      [ErrorType.CONTENT_UNAVAILABLE]: 'This video is no longer available',
      [ErrorType.COPYRIGHT_RESTRICTED]: 'This video cannot be downloaded due to copyright restrictions',
      [ErrorType.PRIVATE_VIDEO]: 'This is a private video and cannot be accessed',
      [ErrorType.DELETED_VIDEO]: 'This video has been deleted',
      [ErrorType.REGION_BLOCKED]: 'This video is not available in your region',
      [ErrorType.AGE_RESTRICTED]: 'This video is age-restricted and cannot be processed',
      [ErrorType.LIVE_STREAM]: 'Live streams cannot be processed at this time',
      [ErrorType.PREMIUM_CONTENT]: 'Premium content requires special access',
      [ErrorType.FILE_TOO_LARGE]: 'The video file is too large to process',
      [ErrorType.MEMORY_LIMIT]: 'Server memory limit reached. Please try with a shorter video',
      [ErrorType.PROCESSING_ERROR]: 'An error occurred while processing the video',
      [ErrorType.STREAM_ERROR]: 'Error occurred while streaming the video',
      [ErrorType.CACHE_ERROR]: 'Caching error occurred',
      [ErrorType.EXTRACTION_FAILED]: 'Failed to extract video information',
      [ErrorType.UNSUPPORTED_FORMAT]: 'This video format is not supported',
      [ErrorType.SERVER_ERROR]: 'Server error occurred. Please try again later',
      [ErrorType.UNKNOWN_ERROR]: 'An unexpected error occurred'
    }
    
    return messages[type] || 'An error occurred while processing your request'
  }

  private generateSuggestedAction(type: ErrorType): string {
    const actions = {
      [ErrorType.INVALID_URL]: 'Please provide a valid YouTube URL (youtube.com or youtu.be)',
      [ErrorType.NETWORK_ERROR]: 'Check your internet connection and try again',
      [ErrorType.TIMEOUT]: 'Try again with a shorter video or better internet connection',
      [ErrorType.RATE_LIMIT]: 'Wait 60 seconds before making another request',
      [ErrorType.CONTENT_UNAVAILABLE]: 'Try a different video',
      [ErrorType.COPYRIGHT_RESTRICTED]: 'This video cannot be processed due to copyright protection',
      [ErrorType.PRIVATE_VIDEO]: 'Use a public video instead',
      [ErrorType.DELETED_VIDEO]: 'This video no longer exists',
      [ErrorType.REGION_BLOCKED]: 'This video is not available in your location',
      [ErrorType.AGE_RESTRICTED]: 'Use a non-age-restricted video',
      [ErrorType.LIVE_STREAM]: 'Wait for the stream to end and try again',
      [ErrorType.PREMIUM_CONTENT]: 'Use a free video instead',
      [ErrorType.FILE_TOO_LARGE]: 'Try with a shorter video (under 10 minutes recommended)',
      [ErrorType.MEMORY_LIMIT]: 'Use a shorter video or try the draft quality setting',
      [ErrorType.PROCESSING_ERROR]: 'Try again in a few moments',
      [ErrorType.STREAM_ERROR]: 'Refresh the page and try again',
      [ErrorType.CACHE_ERROR]: 'Clear cache and try again',
      [ErrorType.EXTRACTION_FAILED]: 'Try a different video or contact support',
      [ErrorType.UNSUPPORTED_FORMAT]: 'This video format is not currently supported',
      [ErrorType.SERVER_ERROR]: 'Try again in a few minutes',
      [ErrorType.UNKNOWN_ERROR]: 'Refresh the page and try again'
    }
    
    return actions[type] || 'Try again or contact support if the problem persists'
  }
}

export class ErrorHandler {
  private fallbackStrategies: FallbackStrategy[] = []
  private maxRetries: number = 3
  private retryDelay: number = 1000

  constructor() {
    this.initializeFallbackStrategies()
  }

  // Check if circuit breaker should be triggered
  private shouldTriggerCircuitBreaker(error: ErrorDetails): boolean {
    return circuitBreakerManager.shouldTriggerCircuitBreaker(error.type)
  }

  // Check if operation can be attempted (circuit breaker)
  canAttemptOperation(errorType: ErrorType, context?: string): boolean {
    return circuitBreakerManager.canAttempt(errorType, context)
  }

  // Record successful operation
  recordSuccess(errorType: ErrorType, context?: string): void {
    circuitBreakerManager.recordSuccess(errorType, context)
  }

  private initializeFallbackStrategies() {
    // Strategy 1: Try different quality settings
    this.fallbackStrategies.push({
      name: 'quality_fallback',
      priority: 1,
      condition: (error) => error.type === ErrorType.FILE_TOO_LARGE || error.type === ErrorType.MEMORY_LIMIT,
      execute: async () => {
        return { strategy: 'reduce_quality', suggestedQuality: 'draft' }
      }
    })

    // Strategy 2: Use alternative extraction method
    this.fallbackStrategies.push({
      name: 'extraction_fallback',
      priority: 2,
      condition: (error) => error.type === ErrorType.EXTRACTION_FAILED,
      execute: async () => {
        return { strategy: 'alternative_extractor', method: 'embed_api' }
      }
    })

    // Strategy 3: Cache bypass
    this.fallbackStrategies.push({
      name: 'cache_bypass',
      priority: 3,
      condition: (error) => error.type === ErrorType.CACHE_ERROR,
      execute: async () => {
        return { strategy: 'bypass_cache', forceRefresh: true }
      }
    })

    // Strategy 4: Enhanced rate limit backoff with adaptive timing
    this.fallbackStrategies.push({
      name: 'rate_limit_backoff',
      priority: 4,
      condition: (error) => error.type === ErrorType.RATE_LIMIT,
      execute: async () => {
        // Adaptive delay based on current load
        const baseDelay = 45000 // 45 seconds base
        const jitter = Math.random() * 30000 // 0-30 seconds jitter
        const adaptiveDelay = baseDelay + jitter
        
        console.log(`Rate limit hit, backing off for ${(adaptiveDelay / 1000).toFixed(1)} seconds`)
        await new Promise(resolve => setTimeout(resolve, adaptiveDelay))
        
        return { 
          strategy: 'retry_with_delay', 
          delay: adaptiveDelay,
          backoffApplied: true
        }
      }
    })

    // Strategy 5: Network error recovery with progressive timeout
    this.fallbackStrategies.push({
      name: 'network_recovery',
      priority: 5,
      condition: (error) => error.type === ErrorType.NETWORK_ERROR,
      execute: async () => {
        // Progressive timeout increase for network issues
        const networkDelay = Math.random() * 10000 + 5000 // 5-15 seconds
        await new Promise(resolve => setTimeout(resolve, networkDelay))
        
        return {
          strategy: 'retry_with_increased_timeout',
          delay: networkDelay,
          timeoutMultiplier: 1.5
        }
      }
    })

    // Strategy 6: Circuit breaker for repeated failures
    this.fallbackStrategies.push({
      name: 'circuit_breaker',
      priority: 6,
      condition: (error) => this.shouldTriggerCircuitBreaker(error),
      execute: async () => {
        const cooldownDelay = 120000 // 2 minutes cooldown
        console.log(`Circuit breaker triggered, cooling down for ${cooldownDelay / 1000} seconds`)
        
        return {
          strategy: 'circuit_breaker_cooldown',
          delay: cooldownDelay,
          skipRetries: true
        }
      }
    })
  }

  // Handle error with automatic fallback attempts
  async handleError(error: Error | YouTubeDownloadError, context?: any): Promise<{
    handled: boolean
    fallbackResult?: any
    finalError?: ErrorDetails
  }> {
    let downloadError: YouTubeDownloadError

    if (error instanceof YouTubeDownloadError) {
      downloadError = error
    } else {
      downloadError = this.classifyError(error, context)
    }

    // Try fallback strategies
    const applicableStrategies = this.fallbackStrategies
      .filter(strategy => strategy.condition(downloadError.details))
      .sort((a, b) => a.priority - b.priority)

    for (const strategy of applicableStrategies) {
      try {
        console.log(`Attempting fallback strategy: ${strategy.name}`)
        const result = await strategy.execute()
        
        return {
          handled: true,
          fallbackResult: {
            ...result,
            strategy: strategy.name
          }
        }
      } catch (fallbackError) {
        console.error(`Fallback strategy ${strategy.name} failed:`, fallbackError)
        continue
      }
    }

    return {
      handled: false,
      finalError: downloadError.details
    }
  }

  // Classify generic errors into specific YouTube download errors
  classifyError(error: Error, context?: any): YouTubeDownloadError {
    const message = error.message.toLowerCase()

    // Network-related errors
    if (message.includes('network') || message.includes('fetch') || message.includes('connection')) {
      return new YouTubeDownloadError({
        type: ErrorType.NETWORK_ERROR,
        message: error.message,
        retryable: true,
        fallbackAvailable: true,
        technicalDetails: error.stack
      })
    }

    // YouTube-specific errors
    if (message.includes('video unavailable') || message.includes('not available')) {
      return new YouTubeDownloadError({
        type: ErrorType.CONTENT_UNAVAILABLE,
        message: error.message,
        retryable: false,
        fallbackAvailable: false
      })
    }

    if (message.includes('private') || message.includes('permission')) {
      return new YouTubeDownloadError({
        type: ErrorType.PRIVATE_VIDEO,
        message: error.message,
        retryable: false,
        fallbackAvailable: false
      })
    }

    if (message.includes('copyright') || message.includes('blocked')) {
      return new YouTubeDownloadError({
        type: ErrorType.COPYRIGHT_RESTRICTED,
        message: error.message,
        retryable: false,
        fallbackAvailable: false
      })
    }

    if (message.includes('timeout') || message.includes('timed out')) {
      return new YouTubeDownloadError({
        type: ErrorType.TIMEOUT,
        message: error.message,
        retryable: true,
        fallbackAvailable: true
      })
    }

    if (message.includes('rate limit') || message.includes('too many requests')) {
      return new YouTubeDownloadError({
        type: ErrorType.RATE_LIMIT,
        message: error.message,
        retryable: true,
        fallbackAvailable: true
      })
    }

    if (message.includes('file too large') || message.includes('size limit')) {
      return new YouTubeDownloadError({
        type: ErrorType.FILE_TOO_LARGE,
        message: error.message,
        retryable: false,
        fallbackAvailable: true
      })
    }

    if (message.includes('memory') || message.includes('heap')) {
      return new YouTubeDownloadError({
        type: ErrorType.MEMORY_LIMIT,
        message: error.message,
        retryable: false,
        fallbackAvailable: true
      })
    }

    // Default to unknown error
    return new YouTubeDownloadError({
      type: ErrorType.UNKNOWN_ERROR,
      message: error.message,
      retryable: true,
      fallbackAvailable: false,
      technicalDetails: error.stack
    })
  }

  // Enhanced retry logic with intelligent exponential backoff
  async retry<T>(
    operation: () => Promise<T>,
    maxAttempts: number = this.maxRetries,
    delay: number = this.retryDelay,
    options: {
      backoffMultiplier?: number
      maxDelay?: number
      jitterRange?: number
      retryCondition?: (error: Error, attempt: number) => boolean
    } = {}
  ): Promise<T> {
    const {
      backoffMultiplier = 2,
      maxDelay = 60000, // 60 seconds max
      jitterRange = 0.3, // 30% jitter
      retryCondition = (error, attempt) => this.shouldRetry(error, attempt)
    } = options

    let lastError: Error

    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      try {
        return await operation()
      } catch (error) {
        lastError = error as Error
        
        // Check if we should retry this error
        if (!retryCondition(lastError, attempt) || attempt === maxAttempts) {
          throw lastError
        }

        // Calculate delay with exponential backoff and jitter
        const baseDelay = delay * Math.pow(backoffMultiplier, attempt - 1)
        const jitter = baseDelay * jitterRange * (Math.random() * 2 - 1)
        const backoffDelay = Math.min(Math.max(baseDelay + jitter, delay), maxDelay)
        
        console.log(`Retry attempt ${attempt} failed, waiting ${backoffDelay.toFixed(0)}ms before retry`)
        
        await new Promise(resolve => setTimeout(resolve, backoffDelay))
      }
    }

    throw lastError!
  }

  // Determine if an error should trigger a retry
  private shouldRetry(error: Error, attempt: number): boolean {
    // Don't retry after too many attempts
    if (attempt >= this.maxRetries) return false

    // Check if it's a YouTube download error with retry flag
    if (error instanceof YouTubeDownloadError) {
      return error.details.retryable
    }

    // Use utility function for generic errors
    return isRetryableError(error)
  }

  // Create error response for API
  createErrorResponse(error: YouTubeDownloadError | ErrorDetails) {
    const details = error instanceof YouTubeDownloadError ? error.details : error

    return {
      success: false,
      error: {
        type: details.type,
        message: details.userMessage,
        code: details.code,
        retryable: details.retryable,
        suggestedAction: details.suggestedAction,
        timestamp: details.timestamp
      },
      technicalDetails: process.env.NODE_ENV === 'development' ? {
        originalMessage: details.message,
        stack: details.technicalDetails
      } : undefined
    }
  }
}

// Singleton instance
export const errorHandler = new ErrorHandler()

// Utility functions for common error patterns
export function isRetryableError(error: Error): boolean {
  const retryablePatterns = [
    /network/i,
    /timeout/i,
    /rate limit/i,
    /temporary/i,
    /503/,
    /502/,
    /500/
  ]

  return retryablePatterns.some(pattern => 
    pattern.test(error.message) || pattern.test(error.name)
  )
}

// Enhanced retry delay estimation with better distribution
export function estimateRetryDelay(
  attempt: number, 
  baseDelay: number = 1000,
  options: {
    maxDelay?: number
    backoffMultiplier?: number
    jitterPercent?: number
  } = {}
): number {
  const { maxDelay = 60000, backoffMultiplier = 2, jitterPercent = 0.3 } = options
  
  // Exponential backoff with jitter
  const exponentialDelay = baseDelay * Math.pow(backoffMultiplier, attempt - 1)
  const jitter = exponentialDelay * jitterPercent * (Math.random() * 2 - 1)
  const finalDelay = exponentialDelay + jitter
  
  return Math.min(Math.max(finalDelay, baseDelay), maxDelay)
}

// Circuit breaker state management
interface CircuitBreakerState {
  failureCount: number
  lastFailureTime: number
  isOpen: boolean
  cooldownPeriod: number
}

class CircuitBreakerManager {
  private states = new Map<string, CircuitBreakerState>()
  private readonly failureThreshold = 5
  private readonly defaultCooldown = 60000 // 1 minute

  shouldTriggerCircuitBreaker(errorType: ErrorType, context?: string): boolean {
    const key = `${errorType}_${context || 'default'}`
    const state = this.getState(key)
    
    // Increment failure count
    state.failureCount++
    state.lastFailureTime = Date.now()
    
    // Check if we should open the circuit
    if (state.failureCount >= this.failureThreshold && !state.isOpen) {
      state.isOpen = true
      state.cooldownPeriod = this.calculateCooldown(state.failureCount)
      console.log(`Circuit breaker opened for ${key}, cooldown: ${state.cooldownPeriod}ms`)
      return true
    }
    
    return state.isOpen
  }

  canAttempt(errorType: ErrorType, context?: string): boolean {
    const key = `${errorType}_${context || 'default'}`
    const state = this.getState(key)
    
    if (!state.isOpen) return true
    
    // Check if cooldown period has passed
    if (Date.now() - state.lastFailureTime > state.cooldownPeriod) {
      state.isOpen = false
      state.failureCount = 0
      console.log(`Circuit breaker closed for ${key}`)
      return true
    }
    
    return false
  }

  recordSuccess(errorType: ErrorType, context?: string): void {
    const key = `${errorType}_${context || 'default'}`
    const state = this.getState(key)
    
    state.failureCount = Math.max(0, state.failureCount - 1)
    if (state.failureCount === 0) {
      state.isOpen = false
    }
  }

  private getState(key: string): CircuitBreakerState {
    if (!this.states.has(key)) {
      this.states.set(key, {
        failureCount: 0,
        lastFailureTime: 0,
        isOpen: false,
        cooldownPeriod: this.defaultCooldown
      })
    }
    return this.states.get(key)!
  }

  private calculateCooldown(failureCount: number): number {
    // Progressive cooldown based on failure count
    return Math.min(this.defaultCooldown * Math.pow(1.5, failureCount - this.failureThreshold), 300000) // Max 5 minutes
  }
}

// Singleton circuit breaker manager
const circuitBreakerManager = new CircuitBreakerManager()

export function createTimeoutPromise<T>(
  promise: Promise<T>,
  timeoutMs: number,
  timeoutMessage: string = 'Operation timed out'
): Promise<T> {
  return Promise.race([
    promise,
    new Promise<never>((_, reject) => {
      setTimeout(() => {
        reject(new YouTubeDownloadError({
          type: ErrorType.TIMEOUT,
          message: timeoutMessage,
          retryable: true,
          fallbackAvailable: true
        }))
      }, timeoutMs)
    })
  ])
}