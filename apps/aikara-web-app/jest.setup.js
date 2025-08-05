import '@testing-library/jest-dom'

// Mock fetch globally for tests
global.fetch = jest.fn()

// Add setImmediate polyfill for Jest environment
if (typeof global.setImmediate === 'undefined') {
  global.setImmediate = (callback, ...args) => {
    return setTimeout(() => callback(...args), 0)
  }
}

// Add TextEncoder/TextDecoder polyfills for Node.js
if (typeof global.TextEncoder === 'undefined') {
  const { TextEncoder, TextDecoder } = require('util')
  global.TextEncoder = TextEncoder
  global.TextDecoder = TextDecoder
}

// Add crypto.subtle polyfill for Node.js
if (typeof global.crypto === 'undefined' || typeof global.crypto.subtle === 'undefined') {
  const { webcrypto } = require('crypto')
  if (!global.crypto) {
    global.crypto = webcrypto
  } else {
    global.crypto.subtle = webcrypto.subtle
  }
}

// Add Request/Response polyfills for API route testing
if (typeof global.Request === 'undefined') {
  global.Request = class MockRequest {
    constructor(input, init = {}) {
      Object.defineProperty(this, 'url', {
        value: input,
        writable: false,
        enumerable: true,
        configurable: false
      })
      this.method = init.method || 'GET'
      this.body = init.body
      this.headers = new Map(Object.entries(init.headers || {}))
    }
    
    async json() {
      return JSON.parse(this.body || '{}')
    }
    
    async text() {
      return this.body || ''
    }
  }
}

if (typeof global.Response === 'undefined') {
  global.Response = class MockResponse {
    constructor(body, init = {}) {
      this.body = body
      this.status = init.status || 200
      this.headers = new Map(Object.entries(init.headers || {}))
      this.ok = this.status >= 200 && this.status < 300
    }
    
    static json(data, init = {}) {
      return new global.Response(JSON.stringify(data), {
        ...init,
        headers: { 'content-type': 'application/json', ...init.headers }
      })
    }
    
    async json() {
      return JSON.parse(this.body || '{}')
    }
    
    async text() {
      return this.body || ''
    }
  }
}

// Mock console methods to reduce test noise
global.console = {
  ...console,
  // Uncomment to ignore specific log levels during tests
  // log: jest.fn(),
  // debug: jest.fn(),
  // info: jest.fn(),
  warn: jest.fn(),
  error: jest.fn(),
}

// Enhanced async handling - don't mock timers for audio tests
const originalSetTimeout = global.setTimeout
const originalClearTimeout = global.clearTimeout

// Only mock timers for non-audio tests
if (!process.env.JEST_AUDIO_TESTS) {
  global.setTimeout = jest.fn((cb, delay) => {
    // For most tests, execute immediately
    if (process.env.NODE_ENV === 'test' && delay < 1000) {
      global.setImmediate(cb) // Use setImmediate for immediate execution
      return { id: Math.random() }
    } else {
      return originalSetTimeout(cb, Math.min(delay, 5000)) // Cap at 5 seconds
    }
  })

  global.clearTimeout = jest.fn()
} else {
  // Keep real timers for audio tests
  global.setTimeout = originalSetTimeout
  global.clearTimeout = originalClearTimeout
}

// Enhanced cleanup with memory leak prevention
afterEach(() => {
  jest.resetAllMocks()
  jest.clearAllTimers()
  
  // Clean up any audio resources
  if (global.cleanupAudioResources) {
    global.cleanupAudioResources()
  }
  
  // Force garbage collection if available (Node.js with --expose-gc)
  if (global.gc) {
    global.gc()
  }
  
  // Clean up any pending promises
  return new Promise(resolve => global.setImmediate(resolve))
})

// Set up test environment variables
process.env.NODE_ENV = 'test'