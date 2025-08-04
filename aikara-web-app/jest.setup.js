import '@testing-library/jest-dom'

// Mock fetch globally for tests
global.fetch = jest.fn()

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

// Mock setTimeout and clearTimeout for tests that use them
global.setTimeout = jest.fn((cb, delay) => {
  // For most tests, execute immediately
  if (process.env.NODE_ENV === 'test') {
    cb()
  }
  return {} as NodeJS.Timeout
})

global.clearTimeout = jest.fn()

// Clean up after each test
afterEach(() => {
  jest.resetAllMocks()
  jest.clearAllTimers()
})

// Set up test environment variables
process.env.NODE_ENV = 'test'