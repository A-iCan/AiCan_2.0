import { defineConfig } from 'vitest/config'

export default defineConfig({
  test: {
    environment: 'node',
    setupFiles: [],
    testTimeout: 30000,
    hookTimeout: 30000,
    teardownTimeout: 30000,
    reporters: ['verbose', 'json'],
    outputFile: {
      json: './test-results/results.json',
      junit: './test-results/results.xml'
    },
    coverage: {
      reporter: ['text', 'json', 'html'],
      reportsDirectory: './test-results/coverage'
    }
  }
})