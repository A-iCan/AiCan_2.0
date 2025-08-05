module.exports = {
  testEnvironment: 'jsdom',
  setupFilesAfterEnv: [
    '<rootDir>/jest.setup.js',
    '<rootDir>/src/__tests__/setup/audio-environment.js'
  ],
  moduleNameMapper: {
    '^@/(.*)$': '<rootDir>/src/$1',
    'fluent-ffmpeg': '<rootDir>/src/__mocks__/fluent-ffmpeg.js',
    'ytdl-core': '<rootDir>/src/__mocks__/ytdl-core.js'
  },
  testMatch: [
    '<rootDir>/src/**/__tests__/**/*.{test,spec}.{js,jsx,ts,tsx}',
    '<rootDir>/src/**/*.{test,spec}.{js,jsx,ts,tsx}'
  ],
  testPathIgnorePatterns: [
    '<rootDir>/src/__tests__/setup/'
  ],
  transform: {
    '^.+\\.(js|jsx|ts|tsx)$': ['babel-jest', { presets: ['next/babel'] }],
  },
  collectCoverageFrom: [
    'src/**/*.{js,jsx,ts,tsx}',
    '!src/**/*.d.ts',
  ],
  // Enhanced timeout configuration for different test types
  testTimeout: 60000, // 60 seconds for complex audio/video processing
  
  // Memory and performance optimizations
  maxWorkers: process.env.CI ? 2 : '50%', // More conservative in CI
  workerIdleMemoryLimit: '1GB', // Limit worker memory
  
  // Heap and resource monitoring
  logHeapUsage: true,
  detectOpenHandles: true,
  forceExit: true,
  detectLeaks: false, // Disable memory leak detection as it's too aggressive
  
  // Cache configuration for better performance
  cacheDirectory: '<rootDir>/node_modules/.cache/jest',
  clearMocks: true,
  resetMocks: true,
  restoreMocks: true,
  
  // Enhanced error handling
  errorOnDeprecated: false, // Some audio libraries may use deprecated APIs
  verbose: process.env.CI ? false : true,
  
  // Custom test environment options for audio processing
  testEnvironmentOptions: {
    url: 'http://localhost:3000',
    resources: 'usable',
    runScripts: 'dangerously',
    pretendToBeVisual: true, // For Web Audio API compatibility
  },
  
  // Async operation handling
  fakeTimers: {
    enableGlobally: false, // Disable for audio tests that need real timing
    advanceTimers: false,
    doNotFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'nextTick']
  },
  
  // Performance testing specific settings
  globals: {
    'ts-jest': {
      tsconfig: {
        jsx: 'react-jsx',
        isolatedModules: true // Faster compilation
      },
    },
    // Enhanced audio processing globals
    'AUDIO_SAMPLE_RATE': 44100,
    'AUDIO_BUFFER_SIZE': 4096,
    'TEST_TIMEOUT_MS': 60000,
    'MAX_AUDIO_DURATION_SEC': 300, // 5 minutes max for tests
    'ENABLE_AUDIO_PROCESSING_LOGS': process.env.CI ? false : true,
    'MOCK_HEAVY_OPERATIONS': process.env.CI ? true : false
  }
};