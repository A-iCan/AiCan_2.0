import { defineConfig } from 'vitest/config'
import { resolve } from 'path'

export default defineConfig({
  test: {
    environment: 'node',
    reporters: ['default', 'junit'],
    outputFile: { 
      junit: 'test-results/junit.xml' 
    },
    hookTimeout: 30000,
    testTimeout: 30000,
    coverage: {
      provider: 'v8',
      reporter: ['text', 'json-summary', 'html'],
      exclude: [
        'node_modules/',
        'test-results/',
        'coverage/',
        '*.config.*',
        '.next/',
        'dist/'
      ]
    },
    // Support workspace structure
    include: [
      'apps/**/*.{test,spec}.{js,mjs,cjs,ts,mts,cts,jsx,tsx}',
      'packages/**/*.{test,spec}.{js,mjs,cjs,ts,mts,cts,jsx,tsx}'
    ],
    exclude: [
      '**/node_modules/**',
      '**/dist/**',
      '**/.next/**'
    ]
  },
  resolve: {
    alias: {
      '@': resolve(__dirname, './apps/aican-fly/src'),
      '@/components': resolve(__dirname, './apps/aican-fly/src/components'),
      '@/lib': resolve(__dirname, './apps/aican-fly/src/lib'),
      '@/app': resolve(__dirname, './apps/aican-fly/src/app')
    }
  }
})