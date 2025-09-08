// Unit tests for YouTube download error handler

import { describe, it, expect, beforeEach, afterEach, jest } from '@jest/globals'
import {
  ErrorType,
  YouTubeDownloadError,
  ErrorHandler,
  errorHandler,
  isRetryableError,
  estimateRetryDelay,
  createTimeoutPromise
} from '../lib/error-handler'

describe('Error Handler', () => {
  describe('YouTubeDownloadError', () => {
    it('should create error with all required properties', () => {
      const error = new YouTubeDownloadError({
        type: ErrorType.INVALID_URL,
        message: 'Test error message'
      })

      expect(error.name).toBe('YouTubeDownloadError')
      expect(error.message).toBe('Test error message')
      expect(error.details.type).toBe(ErrorType.INVALID_URL)
      expect(error.details.message).toBe('Test error message')
      expect(error.details.code).toBe(ErrorType.INVALID_URL)
      expect(error.details.statusCode).toBe(500)
      expect(error.details.retryable).toBe(false)
      expect(error.details.fallbackAvailable).toBe(false)
      expect(error.details.timestamp).toBeGreaterThan(0)
    })

    it('should generate appropriate user messages', () => {
      const testCases = [
        [ErrorType.INVALID_URL, 'The provided URL is not a valid YouTube link'],
        [ErrorType.NETWORK_ERROR, 'Unable to connect to YouTube. Please check your internet connection'],
        [ErrorType.RATE_LIMIT, 'Too many requests. Please wait a moment before trying again'],
        [ErrorType.COPYRIGHT_RESTRICTED, 'This video cannot be downloaded due to copyright restrictions'],
        [ErrorType.FILE_TOO_LARGE, 'The video file is too large to process']
      ]

      testCases.forEach(([errorType, expectedMessage]) => {
        const error = new YouTubeDownloadError({
          type: errorType as ErrorType,
          message: 'Technical message'
        })

        expect(error.details.userMessage).toBe(expectedMessage)
      })
    })

    it('should generate appropriate suggested actions', () => {
      const testCases = [
        [ErrorType.INVALID_URL, 'Please provide a valid YouTube URL (youtube.com or youtu.be)'],
        [ErrorType.RATE_LIMIT, 'Wait 60 seconds before making another request'],
        [ErrorType.FILE_TOO_LARGE, 'Try with a shorter video (under 10 minutes recommended)'],
        [ErrorType.LIVE_STREAM, 'Wait for the stream to end and try again']
      ]

      testCases.forEach(([errorType, expectedAction]) => {
        const error = new YouTubeDownloadError({
          type: errorType as ErrorType,
          message: 'Technical message'
        })

        expect(error.details.suggestedAction).toBe(expectedAction)
      })
    })

    it('should allow custom properties', () => {
      const error = new YouTubeDownloadError({
        type: ErrorType.NETWORK_ERROR,
        message: 'Custom message',
        statusCode: 503,
        retryable: true,
        fallbackAvailable: true,
        userMessage: 'Custom user message',
        technicalDetails: 'Stack trace here'
      })

      expect(error.details.statusCode).toBe(503)
      expect(error.details.retryable).toBe(true)
      expect(error.details.fallbackAvailable).toBe(true)
      expect(error.details.userMessage).toBe('Custom user message')
      expect(error.details.technicalDetails).toBe('Stack trace here')
    })
  })

  describe('ErrorHandler class', () => {
    let handler: ErrorHandler

    beforeEach(() => {
      handler = new ErrorHandler()
    })

    describe('classifyError method', () => {
      it('should classify network errors', () => {
        const networkErrors = [
          new Error('Network request failed'),
          new Error('Failed to fetch'),
          new Error('Connection timeout')
        ]

        networkErrors.forEach(error => {
          const classified = handler.classifyError(error)
          expect(classified.details.type).toBe(ErrorType.NETWORK_ERROR)
          expect(classified.details.retryable).toBe(true)
        })
      })

      it('should classify YouTube-specific errors', () => {
        const testCases = [
          ['Video unavailable', ErrorType.CONTENT_UNAVAILABLE],
          ['Private video', ErrorType.PRIVATE_VIDEO],
          ['Copyright blocked', ErrorType.COPYRIGHT_RESTRICTED],
          ['Request timed out', ErrorType.TIMEOUT],
          ['Rate limit exceeded', ErrorType.RATE_LIMIT],
          ['File too large', ErrorType.FILE_TOO_LARGE],
          ['Memory limit exceeded', ErrorType.MEMORY_LIMIT]
        ]

        testCases.forEach(([message, expectedType]) => {
          const error = new Error(message)
          const classified = handler.classifyError(error)
          expect(classified.details.type).toBe(expectedType)
        })
      })

      it('should fallback to unknown error for unrecognized errors', () => {
        const unknownError = new Error('Some unknown error message')
        const classified = handler.classifyError(unknownError)

        expect(classified.details.type).toBe(ErrorType.UNKNOWN_ERROR)
        expect(classified.details.retryable).toBe(true)
        expect(classified.details.fallbackAvailable).toBe(false)
      })
    })

    describe('handleError method', () => {
      it('should apply fallback strategies for applicable errors', async () => {
        const fileTooLargeError = new YouTubeDownloadError({
          type: ErrorType.FILE_TOO_LARGE,
          message: 'File is too large'
        })

        const result = await handler.handleError(fileTooLargeError)

        expect(result.handled).toBe(true)
        expect(result.fallbackResult).toBeDefined()
        expect(result.fallbackResult?.strategy).toBe('quality_fallback')
      })

      it('should handle rate limit errors with backoff strategy', async () => {
        const rateLimitError = new YouTubeDownloadError({
          type: ErrorType.RATE_LIMIT,
          message: 'Rate limit exceeded'
        })

        // Mock setTimeout to avoid actual delay in tests
        const originalSetTimeout = global.setTimeout
        global.setTimeout = jest.fn((callback, delay) => {
          callback()
          return {} as NodeJS.Timeout
        })

        const result = await handler.handleError(rateLimitError)

        expect(result.handled).toBe(true)
        expect(result.fallbackResult?.strategy).toBe('rate_limit_backoff')

        global.setTimeout = originalSetTimeout
      })

      it('should return unhandled for non-applicable errors', async () => {
        const nonRetryableError = new YouTubeDownloadError({
          type: ErrorType.COPYRIGHT_RESTRICTED,
          message: 'Copyright restricted'
        })

        const result = await handler.handleError(nonRetryableError)

        expect(result.handled).toBe(false)
        expect(result.finalError).toBeDefined()
        expect(result.finalError?.type).toBe(ErrorType.COPYRIGHT_RESTRICTED)
      })
    })

    describe('retry method', () => {
      it('should succeed on first attempt', async () => {
        const successfulOperation = jest.fn().mockResolvedValue('success')

        const result = await handler.retry(successfulOperation)

        expect(result).toBe('success')
        expect(successfulOperation).toHaveBeenCalledTimes(1)
      })

      it('should retry on failure and eventually succeed', async () => {
        let attempts = 0
        const operationThatSucceedsOnThirdTry = jest.fn().mockImplementation(() => {
          attempts++
          if (attempts < 3) {
            throw new Error('Temporary failure')
          }
          return Promise.resolve('success')
        })

        // Mock setTimeout to avoid delays in tests
        const originalSetTimeout = global.setTimeout
        global.setTimeout = jest.fn((callback) => {
          callback()
          return {} as NodeJS.Timeout
        })

        const result = await handler.retry(operationThatSucceedsOnThirdTry, 3, 100)

        expect(result).toBe('success')
        expect(operationThatSucceedsOnThirdTry).toHaveBeenCalledTimes(3)

        global.setTimeout = originalSetTimeout
      })

      it('should throw after max attempts exceeded', async () => {
        const alwaysFailingOperation = jest.fn().mockRejectedValue(new Error('Always fails'))

        // Mock setTimeout to avoid delays in tests
        const originalSetTimeout = global.setTimeout
        global.setTimeout = jest.fn((callback) => {
          callback()
          return {} as NodeJS.Timeout
        })

        await expect(handler.retry(alwaysFailingOperation, 2, 100)).rejects.toThrow('Always fails')
        expect(alwaysFailingOperation).toHaveBeenCalledTimes(2)

        global.setTimeout = originalSetTimeout
      })
    })

    describe('createErrorResponse method', () => {
      it('should create structured error response', () => {
        const error = new YouTubeDownloadError({
          type: ErrorType.INVALID_URL,
          message: 'Invalid URL provided',
          statusCode: 400,
          retryable: false
        })

        const response = handler.createErrorResponse(error)

        expect(response.success).toBe(false)
        expect(response.error.type).toBe(ErrorType.INVALID_URL)
        expect(response.error.message).toBe('The provided URL is not a valid YouTube link')
        expect(response.error.code).toBe(ErrorType.INVALID_URL)
        expect(response.error.retryable).toBe(false)
        expect(response.error.timestamp).toBeGreaterThan(0)
      })

      it('should include technical details in development mode', () => {
        const originalEnv = process.env.NODE_ENV
        process.env.NODE_ENV = 'development'

        const error = new YouTubeDownloadError({
          type: ErrorType.NETWORK_ERROR,
          message: 'Network failure',
          technicalDetails: 'Stack trace here'
        })

        const response = handler.createErrorResponse(error)

        expect(response.technicalDetails).toBeDefined()
        expect(response.technicalDetails?.originalMessage).toBe('Network failure')
        expect(response.technicalDetails?.stack).toBe('Stack trace here')

        process.env.NODE_ENV = originalEnv
      })

      it('should exclude technical details in production mode', () => {
        const originalEnv = process.env.NODE_ENV
        process.env.NODE_ENV = 'production'

        const error = new YouTubeDownloadError({
          type: ErrorType.NETWORK_ERROR,
          message: 'Network failure',
          technicalDetails: 'Stack trace here'
        })

        const response = handler.createErrorResponse(error)

        expect(response.technicalDetails).toBeUndefined()

        process.env.NODE_ENV = originalEnv
      })
    })
  })

  describe('Utility functions', () => {
    describe('isRetryableError', () => {
      it('should identify retryable errors', () => {
        const retryableErrors = [
          new Error('Network error occurred'),
          new Error('Request timeout'),
          new Error('Rate limit exceeded'),
          new Error('Temporary server error'),
          new Error('503 Service Unavailable'),
          new Error('502 Bad Gateway')
        ]

        retryableErrors.forEach(error => {
          expect(isRetryableError(error)).toBe(true)
        })
      })

      it('should identify non-retryable errors', () => {
        const nonRetryableErrors = [
          new Error('Copyright violation'),
          new Error('Invalid request format'),
          new Error('Authentication failed')
        ]

        nonRetryableErrors.forEach(error => {
          expect(isRetryableError(error)).toBe(false)
        })
      })
    })

    describe('estimateRetryDelay', () => {
      it('should calculate exponential backoff delay', () => {
        expect(estimateRetryDelay(1, 1000)).toBeGreaterThanOrEqual(1000)
        expect(estimateRetryDelay(1, 1000)).toBeLessThan(2000)

        expect(estimateRetryDelay(2, 1000)).toBeGreaterThanOrEqual(2000)
        expect(estimateRetryDelay(2, 1000)).toBeLessThan(3000)

        expect(estimateRetryDelay(3, 1000)).toBeGreaterThanOrEqual(4000)
        expect(estimateRetryDelay(3, 1000)).toBeLessThan(5000)
      })

      it('should cap delay at maximum value', () => {
        const delay = estimateRetryDelay(10, 1000) // Very high attempt number
        expect(delay).toBeLessThanOrEqual(30000) // Should be capped at 30 seconds
      })
    })

    describe('createTimeoutPromise', () => {
      beforeEach(() => {
        jest.useFakeTimers()
      })

      afterEach(() => {
        jest.useRealTimers()
      })

      it('should resolve with promise result if completed in time', async () => {
        const fastPromise = Promise.resolve('success')
        const timeoutPromise = createTimeoutPromise(fastPromise, 1000, 'Timeout')

        const result = await timeoutPromise
        expect(result).toBe('success')
      })

      it('should reject with timeout error if promise takes too long', async () => {
        const slowPromise = new Promise(resolve => {
          setTimeout(() => resolve('too late'), 2000)
        })

        const timeoutPromise = createTimeoutPromise(slowPromise, 1000, 'Custom timeout message')

        // Fast-forward time to trigger timeout
        jest.advanceTimersByTime(1000)

        await expect(timeoutPromise).rejects.toThrow(YouTubeDownloadError)
        await expect(timeoutPromise).rejects.toMatchObject({
          details: expect.objectContaining({
            type: ErrorType.TIMEOUT,
            message: 'Custom timeout message'
          })
        })
      })

      it('should use default timeout message', async () => {
        const slowPromise = new Promise(resolve => {
          setTimeout(() => resolve('too late'), 2000)
        })

        const timeoutPromise = createTimeoutPromise(slowPromise, 1000)

        jest.advanceTimersByTime(1000)

        await expect(timeoutPromise).rejects.toMatchObject({
          details: expect.objectContaining({
            message: 'Operation timed out'
          })
        })
      })
    })
  })

  describe('Global error handler instance', () => {
    it('should provide singleton error handler', () => {
      expect(errorHandler).toBeInstanceOf(ErrorHandler)
      expect(errorHandler).toBe(errorHandler) // Same instance
    })
  })

  describe('Error type completeness', () => {
    it('should have all expected error types defined', () => {
      const expectedTypes = [
        'INVALID_URL',
        'NETWORK_ERROR',
        'TIMEOUT',
        'RATE_LIMIT',
        'CONTENT_UNAVAILABLE',
        'COPYRIGHT_RESTRICTED',
        'PRIVATE_VIDEO',
        'DELETED_VIDEO',
        'REGION_BLOCKED',
        'AGE_RESTRICTED',
        'LIVE_STREAM',
        'PREMIUM_CONTENT',
        'FILE_TOO_LARGE',
        'MEMORY_LIMIT',
        'PROCESSING_ERROR',
        'STREAM_ERROR',
        'CACHE_ERROR',
        'EXTRACTION_FAILED',
        'UNSUPPORTED_FORMAT',
        'SERVER_ERROR',
        'UNKNOWN_ERROR'
      ]

      expectedTypes.forEach(type => {
        expect(ErrorType).toHaveProperty(type)
      })
    })
  })
})
